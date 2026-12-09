#!/usr/bin/env python3
"""Ensure the deployment host exists and prepare pinned SSH access."""

from __future__ import annotations

import base64
import binascii
import ipaddress
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


INSTANCE_NAME = "techstyle-ec2"
MANAGED_BY = "techstyle-deploy-workflow"
KEY_PAIR_NAME = "techstyle-deploy"
SECURITY_GROUP_NAME = "techstyle-deploy"
AMI_PARAMETER = (
    "/aws/service/canonical/ubuntu/server/22.04/stable/current/"
    "amd64/hvm/ebs-gp2/ami-id"
)
HOST_KEY_MARKER = "TECHSTYLE_SSH_HOST_KEY="


def run_aws(
    *args: str, output_json: bool = True, allow_empty_json: bool = False
) -> Any:
    command = ["aws", "--no-cli-pager", *args]
    if output_json:
        command.extend(["--output", "json"])
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        action = " ".join(args[:2])
        detail = result.stderr.strip() or f"exit status {result.returncode}"
        raise RuntimeError(f"AWS {action} failed: {detail}")
    if not output_json:
        return None
    action = " ".join(args[:2])
    if not result.stdout.strip():
        if allow_empty_json:
            return {}
        raise RuntimeError(f"AWS {action} returned an empty JSON response")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"AWS {action} returned invalid JSON") from error


def aws_json(*args: str, allow_empty_json: bool = False) -> Any:
    return run_aws(*args, allow_empty_json=allow_empty_json)


def aws_wait(*args: str) -> None:
    run_aws(*args, output_json=False)


def require_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise RuntimeError(f"Required environment value {name} is empty")
    return value


def write_github_value(file_env: str, name: str, value: str) -> None:
    path = Path(require_env(file_env))
    with path.open("a", encoding="utf-8") as output:
        output.write(f"{name}={value}\n")


def prepare_ssh_key() -> tuple[Path, Path, str]:
    temp = Path(require_env("RUNNER_TEMP"))
    temp.mkdir(parents=True, exist_ok=True)
    private_key = temp / "techstyle-ssh-key"
    public_key = temp / "techstyle-ssh-public-key"
    private_key.write_text(require_env("EC2_SSH_PRIVATE_KEY").strip() + "\n")
    private_key.chmod(0o600)
    public = subprocess.run(
        ["ssh-keygen", "-y", "-f", str(private_key)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    fields = public.split()
    if len(fields) < 2:
        raise RuntimeError("EC2_SSH_PRIVATE_KEY did not produce a valid public key")
    public_key.write_text(" ".join(fields[:2]) + "\n")
    public_key.chmod(0o600)
    return private_key, public_key, " ".join(fields[:2])


def ensure_imported_key_pair(public_key_file: Path, public_key: str) -> None:
    pairs = aws_json("ec2", "describe-key-pairs", "--include-public-key").get(
        "KeyPairs", []
    )
    pair = next(
        (item for item in pairs if item.get("KeyName") == KEY_PAIR_NAME), None
    )
    if pair:
        stored_key = " ".join((pair.get("PublicKey") or "").split()[:2])
        if stored_key != public_key:
            raise RuntimeError(
                f"AWS key pair {KEY_PAIR_NAME} does not match EC2_SSH_PRIVATE_KEY"
            )
        return
    aws_json(
        "ec2",
        "import-key-pair",
        "--key-name",
        KEY_PAIR_NAME,
        "--public-key-material",
        f"fileb://{public_key_file}",
    )


def get_instances() -> list[dict[str, Any]]:
    response = aws_json(
        "ec2",
        "describe-instances",
        "--filters",
        f"Name=tag:Name,Values={INSTANCE_NAME}",
        "Name=instance-state-name,Values=pending,running,rebooting,stopping,stopped,shutting-down",
    )
    return [
        instance
        for reservation in response.get("Reservations", [])
        for instance in reservation.get("Instances", [])
    ]


def default_vpc_and_subnet() -> tuple[str, str]:
    vpcs = aws_json(
        "ec2", "describe-vpcs", "--filters", "Name=isDefault,Values=true"
    ).get("Vpcs", [])
    if len(vpcs) != 1:
        raise RuntimeError("Expected exactly one default VPC in the deployment region")
    vpc_id = vpcs[0]["VpcId"]
    subnets = aws_json(
        "ec2",
        "describe-subnets",
        "--filters",
        f"Name=vpc-id,Values={vpc_id}",
        "Name=default-for-az,Values=true",
    ).get("Subnets", [])
    if not subnets:
        raise RuntimeError("The default VPC has no available default subnet")
    subnet = sorted(subnets, key=lambda item: item["AvailabilityZone"])[0]
    return vpc_id, subnet["SubnetId"]


def ensure_security_group(vpc_id: str) -> str:
    groups = aws_json(
        "ec2",
        "describe-security-groups",
        "--filters",
        f"Name=vpc-id,Values={vpc_id}",
        f"Name=group-name,Values={SECURITY_GROUP_NAME}",
    ).get("SecurityGroups", [])
    if len(groups) > 1:
        raise RuntimeError(
            f"More than one {SECURITY_GROUP_NAME} security group exists in the default VPC"
        )
    if groups:
        group_id = groups[0]["GroupId"]
    else:
        response = aws_json(
            "ec2",
            "create-security-group",
            "--group-name",
            SECURITY_GROUP_NAME,
            "--description",
            "TechStyle deployment host; HTTP public, SSH runner-scoped",
            "--vpc-id",
            vpc_id,
            "--tag-specifications",
            json.dumps(
                [
                    {
                        "ResourceType": "security-group",
                        "Tags": [
                            {"Key": "Name", "Value": SECURITY_GROUP_NAME},
                            {"Key": "ManagedBy", "Value": MANAGED_BY},
                        ],
                    }
                ]
            ),
        )
        group_id = response["GroupId"]
    ensure_http_ingress(group_id)
    return group_id


def ensure_http_ingress(group_id: str) -> None:
    group = aws_json(
        "ec2", "describe-security-groups", "--group-ids", group_id
    )["SecurityGroups"][0]
    for permission in group.get("IpPermissions", []):
        protocol = permission.get("IpProtocol")
        allows_http = protocol == "-1" or (
            protocol == "tcp"
            and permission.get("FromPort") is not None
            and permission.get("ToPort") is not None
            and permission["FromPort"] <= 80 <= permission["ToPort"]
        )
        if allows_http and any(
            item.get("CidrIp") == "0.0.0.0/0"
            for item in permission.get("IpRanges", [])
        ):
            return
    aws_json(
        "ec2",
        "authorize-security-group-ingress",
        "--group-id",
        group_id,
        "--ip-permissions",
        json.dumps(
            [
                {
                    "IpProtocol": "tcp",
                    "FromPort": 80,
                    "ToPort": 80,
                    "IpRanges": [
                        {
                            "CidrIp": "0.0.0.0/0",
                            "Description": "Public TechStyle web traffic",
                        }
                    ],
                }
            ]
        ),
    )


def create_instance(public_key_file: Path, public_key: str) -> str:
    ensure_imported_key_pair(public_key_file, public_key)
    vpc_id, subnet_id = default_vpc_and_subnet()
    group_id = ensure_security_group(vpc_id)
    image = aws_json("ssm", "get-parameter", "--name", AMI_PARAMETER)[
        "Parameter"
    ]["Value"]
    image_info = aws_json("ec2", "describe-images", "--image-ids", image)[
        "Images"
    ][0]
    root_device = image_info.get("RootDeviceName")
    if not root_device:
        raise RuntimeError("Could not determine the Ubuntu AMI root device")

    response = aws_json(
        "ec2",
        "run-instances",
        "--image-id",
        image,
        "--instance-type",
        "t3.small",
        "--key-name",
        KEY_PAIR_NAME,
        "--network-interfaces",
        json.dumps(
            [
                {
                    "AssociatePublicIpAddress": True,
                    "DeviceIndex": 0,
                    "SubnetId": subnet_id,
                    "Groups": [group_id],
                }
            ]
        ),
        "--block-device-mappings",
        json.dumps(
            [
                {
                    "DeviceName": root_device,
                    "Ebs": {
                        "VolumeSize": 20,
                        "VolumeType": "gp3",
                        "DeleteOnTermination": True,
                        "Encrypted": True,
                    },
                }
            ]
        ),
        "--user-data",
        f"file://{Path(__file__).with_name('ec2-user-data.sh')}",
        "--tag-specifications",
        json.dumps(
            [
                {
                    "ResourceType": "instance",
                    "Tags": [
                        {"Key": "Name", "Value": INSTANCE_NAME},
                        {"Key": "ManagedBy", "Value": MANAGED_BY},
                    ],
                },
                {
                    "ResourceType": "volume",
                    "Tags": [
                        {"Key": "Name", "Value": f"{INSTANCE_NAME}-root"},
                        {"Key": "ManagedBy", "Value": MANAGED_BY},
                    ],
                },
            ]
        ),
        "--count",
        "1",
    )
    instances = response.get("Instances", [])
    if len(instances) != 1 or not instances[0].get("InstanceId"):
        raise RuntimeError("AWS did not return the newly created EC2 instance ID")
    return instances[0]["InstanceId"]


def start_or_create_instance(
    public_key_file: Path, public_key: str
) -> tuple[str, bool]:
    instances = get_instances()
    if len(instances) > 1:
        ids = ", ".join(item.get("InstanceId", "unknown") for item in instances)
        raise RuntimeError(
            f"Multiple active instances are tagged Name={INSTANCE_NAME}: {ids}"
        )
    if not instances:
        return create_instance(public_key_file, public_key), True

    instance = instances[0]
    instance_id = instance["InstanceId"]
    state = instance["State"]["Name"]
    if state == "stopped":
        aws_json("ec2", "start-instances", "--instance-ids", instance_id)
    elif state in {"stopping", "shutting-down"}:
        raise RuntimeError(
            f"Deployment instance {instance_id} is {state}; retry after it stops"
        )
    aws_wait("ec2", "wait", "instance-running", "--instance-ids", instance_id)
    return instance_id, False


def get_instance_details(instance_id: str) -> dict[str, Any]:
    response = aws_json(
        "ec2",
        "describe-instances",
        "--instance-ids",
        instance_id,
    )
    for reservation in response.get("Reservations", []):
        for instance in reservation.get("Instances", []):
            if instance.get("InstanceId") == instance_id:
                return instance
    raise RuntimeError(f"Could not retrieve deployment instance {instance_id}")


def get_runner_ip() -> str:
    result = subprocess.run(
        ["curl", "-4fsS", "--max-time", "10", "https://checkip.amazonaws.com"],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        address = ipaddress.ip_address(result.stdout.strip())
    except ValueError as error:
        raise RuntimeError("Could not determine the GitHub runner's public IPv4") from error
    if address.version != 4:
        raise RuntimeError("The GitHub runner IP service did not return IPv4")
    return str(address)


def allow_runner_ssh(group_id: str) -> None:
    runner_cidr = f"{get_runner_ip()}/32"
    rules = aws_json(
        "ec2",
        "describe-security-group-rules",
        "--filters",
        f"Name=group-id,Values={group_id}",
    ).get("SecurityGroupRules", [])
    existing = next(
        (
            rule
            for rule in rules
            if not rule.get("IsEgress")
            and rule.get("IpProtocol") == "tcp"
            and rule.get("FromPort") == 22
            and rule.get("ToPort") == 22
            and rule.get("CidrIpv4") == runner_cidr
        ),
        None,
    )
    if existing:
        if existing.get("Description") == "techstyle-github-runner":
            write_github_value("GITHUB_OUTPUT", "group", group_id)
            write_github_value("GITHUB_OUTPUT", "rule", existing["SecurityGroupRuleId"])
        return

    response = aws_json(
        "ec2",
        "authorize-security-group-ingress",
        "--group-id",
        group_id,
        "--ip-permissions",
        json.dumps(
            [
                {
                    "IpProtocol": "tcp",
                    "FromPort": 22,
                    "ToPort": 22,
                    "IpRanges": [
                        {
                            "CidrIp": runner_cidr,
                            "Description": "techstyle-github-runner",
                        }
                    ],
                }
            ]
        ),
    )
    created = response.get("SecurityGroupRules", [])
    if len(created) != 1 or not created[0].get("SecurityGroupRuleId"):
        raise RuntimeError("AWS did not return the temporary SSH rule ID")
    write_github_value("GITHUB_OUTPUT", "group", group_id)
    write_github_value("GITHUB_OUTPUT", "rule", created[0]["SecurityGroupRuleId"])


def decode_console_output(output: str) -> str:
    compact = "".join(output.split())
    try:
        decoded = base64.b64decode(compact, validate=True)
        return decoded.decode("utf-8", errors="replace")
    except (ValueError, binascii.Error):
        return output


def console_host_key(instance_id: str) -> str | None:
    response = aws_json(
        "ec2",
        "get-console-output",
        "--instance-id",
        instance_id,
        "--latest",
        allow_empty_json=True,
    )
    output = response.get("Output") or ""
    decoded = decode_console_output(output)
    match = re.search(
        rf"{HOST_KEY_MARKER}(ssh-ed25519 [A-Za-z0-9+/]+={{0,2}})",
        decoded,
    )
    return match.group(1) if match else None


def legacy_host_key() -> str | None:
    for line in os.environ.get("EC2_KNOWN_HOSTS", "").splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1].startswith(
            ("ssh-", "ecdsa-sha2-", "sk-")
        ):
            return " ".join(fields[1:3])
    return None


def prepare_known_hosts(
    host: str,
    instance_id: str,
    is_new_instance: bool,
    is_managed: bool,
    tags: list[dict[str, str]],
) -> None:
    key = next(
        (
            tag.get("Value")
            for tag in tags
            if tag.get("Key") == "TechStyleSshHostKey"
        ),
        None,
    )
    if not key:
        key = console_host_key(instance_id)
    if not key and (is_new_instance or is_managed):
        for _ in range(60):
            time.sleep(5)
            key = console_host_key(instance_id)
            if key:
                break
    if not key:
        if is_new_instance or is_managed:
            raise RuntimeError(
                "Could not retrieve the managed EC2 SSH host key from AWS console output"
            )
        key = legacy_host_key()
    if not key:
        raise RuntimeError(
            "No SSH host key is available; set EC2_KNOWN_HOSTS for this existing host"
        )
    if (is_new_instance or is_managed) and not any(
        tag.get("Key") == "TechStyleSshHostKey" for tag in tags
    ):
        run_aws(
            "ec2",
            "create-tags",
            "--resources",
            instance_id,
            "--tags",
            json.dumps([{"Key": "TechStyleSshHostKey", "Value": key}]),
            output_json=False,
        )
    known_hosts = Path(require_env("RUNNER_TEMP")) / "techstyle-known-hosts"
    known_hosts.write_text(f"{host} {key}\n", encoding="utf-8")
    known_hosts.chmod(0o600)


def ensure_deployment_host() -> None:
    require_env("AWS_REGION")
    _, public_key_file, public_key = prepare_ssh_key()
    instance_id, is_new = start_or_create_instance(public_key_file, public_key)
    aws_wait("ec2", "wait", "instance-status-ok", "--instance-ids", instance_id)
    instance = get_instance_details(instance_id)
    host = instance.get("PublicIpAddress")
    if not host:
        raise RuntimeError(f"Deployment instance {instance_id} has no public IPv4")
    groups = instance.get("SecurityGroups", [])
    if not groups:
        raise RuntimeError(f"Deployment instance {instance_id} has no security group")
    group_id = groups[0]["GroupId"]
    ensure_http_ingress(group_id)
    allow_runner_ssh(group_id)
    write_github_value("GITHUB_ENV", "EC2_HOST", host)
    write_github_value("GITHUB_OUTPUT", "instance_id", instance_id)
    managed = any(
        tag.get("Key") == "ManagedBy" and tag.get("Value") == MANAGED_BY
        for tag in instance.get("Tags", [])
    )
    prepare_known_hosts(host, instance_id, is_new, managed, instance.get("Tags", []))


if __name__ == "__main__":
    try:
        ensure_deployment_host()
    except (
        RuntimeError,
        subprocess.CalledProcessError,
        KeyError,
        json.JSONDecodeError,
    ) as error:
        message = str(error).replace("\n", " ")
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            message = error.stderr.strip().replace("\n", " ")
        print(f"::error::{message}", file=sys.stderr)
        raise SystemExit(1) from error
