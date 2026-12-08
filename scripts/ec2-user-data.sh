#!/bin/bash
set -eu

apt-get update -y
apt-get install -y docker.io docker-compose-v2
usermod -aG docker ubuntu
systemctl enable --now docker
ssh-keygen -A
printf 'TECHSTYLE_SSH_HOST_KEY=%s\n' \
  "$(cat /etc/ssh/ssh_host_ed25519_key.pub)" > /dev/console
