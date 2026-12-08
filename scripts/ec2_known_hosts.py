"""Read SSH public host keys from the authenticated EC2 console API."""

import base64
import binascii
import json
import re
import subprocess
import sys
import time


def console_key(instance_id):
    result = subprocess.run(
        ["aws", "ec2", "get-console-output", "--latest", "--instance-id", instance_id,
         "--query", "Output", "--output", "text", "--no-cli-pager"],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    output = result.stdout
    if "TECHSTYLE_HOST_KEY" not in output:
        try:
            output = base64.b64decode(output.strip(), validate=True).decode("utf-8", errors="replace")
        except binascii.Error:
            return None
    return re.search(r"TECHSTYLE_HOST_KEY (ssh-ed25519 [A-Za-z0-9+/=]+)", output)


def main():
    pending = list(json.load(sys.stdin).values())
    keys = []
    deadline = time.monotonic() + 300
    while pending and time.monotonic() < deadline:
        for node in pending[:]:
            match = console_key(node["id"])
            if match:
                keys.append(f"{node['public_ip']} {match.group(1)}")
                pending.remove(node)
        if pending:
            time.sleep(10)
    if pending:
        raise SystemExit("No console host key received for: " + ", ".join(node["id"] for node in pending))
    print("\n".join(keys))


if __name__ == "__main__":
    main()
