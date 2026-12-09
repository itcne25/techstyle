import base64
import json
from unittest.mock import Mock

import pytest

from scripts import ensure_deploy_ec2


def test_missing_deployment_instance_is_created(monkeypatch, tmp_path):
    create_instance = Mock(return_value="i-new")
    monkeypatch.setattr(ensure_deploy_ec2, "get_instances", lambda: [])
    monkeypatch.setattr(ensure_deploy_ec2, "create_instance", create_instance)

    result = ensure_deploy_ec2.start_or_create_instance(
        tmp_path / "public-key", "ssh-ed25519 test-key"
    )

    assert result == ("i-new", True)
    create_instance.assert_called_once_with(
        tmp_path / "public-key", "ssh-ed25519 test-key"
    )


def test_new_instance_uses_imported_key_and_encrypted_root_volume(
    monkeypatch, tmp_path
):
    public_key = tmp_path / "public-key"
    aws_json = Mock(
        side_effect=[
            {"Parameter": {"Value": "ami-ubuntu"}},
            {"Images": [{"RootDeviceName": "/dev/sda1"}]},
            {"Instances": [{"InstanceId": "i-new"}]},
        ]
    )
    ensure_key_pair = Mock()
    monkeypatch.setattr(ensure_deploy_ec2, "aws_json", aws_json)
    monkeypatch.setattr(
        ensure_deploy_ec2, "ensure_imported_key_pair", ensure_key_pair
    )
    monkeypatch.setattr(
        ensure_deploy_ec2,
        "default_vpc_and_subnet",
        lambda: ("vpc-test", "subnet-test"),
    )
    monkeypatch.setattr(
        ensure_deploy_ec2, "ensure_security_group", lambda _vpc: "sg-test"
    )

    assert (
        ensure_deploy_ec2.create_instance(public_key, "ssh-ed25519 test-key")
        == "i-new"
    )

    ensure_key_pair.assert_called_once_with(public_key, "ssh-ed25519 test-key")
    command = aws_json.call_args_list[-1].args
    assert command[:3] == ("ec2", "run-instances", "--image-id")
    assert command[command.index("--key-name") + 1] == "techstyle-deploy"
    assert command[command.index("--count") + 1] == "1"
    network = json.loads(command[command.index("--network-interfaces") + 1])
    assert network[0]["AssociatePublicIpAddress"] is True
    assert network[0]["Groups"] == ["sg-test"]
    block_device = json.loads(
        command[command.index("--block-device-mappings") + 1]
    )[0]
    assert block_device["Ebs"] == {
        "VolumeSize": 20,
        "VolumeType": "gp3",
        "DeleteOnTermination": True,
        "Encrypted": True,
    }


def test_stopped_deployment_instance_is_started(monkeypatch):
    monkeypatch.setattr(
        ensure_deploy_ec2,
        "get_instances",
        lambda: [{"InstanceId": "i-stopped", "State": {"Name": "stopped"}}],
    )
    aws_json = Mock(return_value={})
    aws_wait = Mock()
    monkeypatch.setattr(ensure_deploy_ec2, "aws_json", aws_json)
    monkeypatch.setattr(ensure_deploy_ec2, "aws_wait", aws_wait)

    result = ensure_deploy_ec2.start_or_create_instance(
        "/tmp/public-key", "ssh-ed25519 test-key"
    )

    assert result == ("i-stopped", False)
    aws_json.assert_called_once_with(
        "ec2", "start-instances", "--instance-ids", "i-stopped"
    )
    aws_wait.assert_called_once_with(
        "ec2", "wait", "instance-running", "--instance-ids", "i-stopped"
    )


def test_multiple_deployment_instances_fail_closed(monkeypatch):
    monkeypatch.setattr(
        ensure_deploy_ec2,
        "get_instances",
        lambda: [
            {"InstanceId": "i-one", "State": {"Name": "running"}},
            {"InstanceId": "i-two", "State": {"Name": "running"}},
        ],
    )

    with pytest.raises(RuntimeError, match="Multiple active instances"):
        ensure_deploy_ec2.start_or_create_instance("/tmp/public-key", "ssh-ed25519 key")


def test_console_host_key_decodes_authenticated_console_output(monkeypatch):
    host_key = "ssh-ed25519 YWJjZA=="
    output = base64.b64encode(
        f"TECHSTYLE_SSH_HOST_KEY={host_key}\n".encode()
    ).decode()
    monkeypatch.setattr(
        ensure_deploy_ec2,
        "aws_json",
        lambda *args, **_kwargs: {"Output": output},
    )

    assert ensure_deploy_ec2.console_host_key("i-new") == host_key


def test_console_host_key_treats_empty_response_as_not_ready(monkeypatch):
    aws_json = Mock(return_value={})
    monkeypatch.setattr(ensure_deploy_ec2, "aws_json", aws_json)

    assert ensure_deploy_ec2.console_host_key("i-new") is None
    aws_json.assert_called_once_with(
        "ec2",
        "get-console-output",
        "--instance-id",
        "i-new",
        "--latest",
        allow_empty_json=True,
    )


def test_run_aws_reports_empty_json_for_required_responses(monkeypatch):
    monkeypatch.setattr(
        ensure_deploy_ec2.subprocess,
        "run",
        lambda *_args, **_kwargs: Mock(returncode=0, stdout="", stderr=""),
    )

    assert (
        ensure_deploy_ec2.run_aws(
            "ec2", "get-console-output", allow_empty_json=True
        )
        == {}
    )
    with pytest.raises(
        RuntimeError,
        match="AWS ec2 describe-instances returned an empty JSON response",
    ):
        ensure_deploy_ec2.run_aws("ec2", "describe-instances")


def test_new_instance_pins_and_persists_its_console_host_key(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    run = Mock(return_value=Mock(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(ensure_deploy_ec2.subprocess, "run", run)
    monkeypatch.setattr(
        ensure_deploy_ec2,
        "console_host_key",
        lambda _instance_id: "ssh-ed25519 YWJjZA==",
    )

    ensure_deploy_ec2.prepare_known_hosts(
        "203.0.113.7", "i-new", True, True, []
    )

    assert (tmp_path / "techstyle-known-hosts").read_text() == (
        "203.0.113.7 ssh-ed25519 YWJjZA==\n"
    )
    run.assert_called_once_with(
        [
            "aws",
            "--no-cli-pager",
            "ec2",
            "create-tags",
            "--resources",
            "i-new",
            "--tags",
            '[{"Key": "TechStyleSshHostKey", "Value": "ssh-ed25519 YWJjZA=="}]',
        ],
        capture_output=True,
        text=True,
    )


def test_existing_instance_reuses_pinned_key_at_current_ip(monkeypatch, tmp_path):
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    monkeypatch.setenv(
        "EC2_KNOWN_HOSTS", "198.51.100.4 ssh-ed25519 old-pinned-key"
    )
    monkeypatch.setattr(
        ensure_deploy_ec2, "console_host_key", lambda _instance_id: None
    )
    monkeypatch.setattr(ensure_deploy_ec2, "aws_json", Mock())

    ensure_deploy_ec2.prepare_known_hosts(
        "203.0.113.7", "i-existing", False, False, []
    )

    assert (tmp_path / "techstyle-known-hosts").read_text() == (
        "203.0.113.7 ssh-ed25519 old-pinned-key\n"
    )
