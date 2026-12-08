#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 18 — Terraform und Ansible"
check_file_contains "ci-workflow" "S3-Backend mit State Lock" "terraform/*.tf" "use_lockfile"
check_file_contains "ci-workflow" "Dynamisches EC2-Inventar" "ansible/inventory.aws_ec2.yml" "amazon.aws.aws_ec2"
check_file_contains "ci-workflow" "Provisionierungsworkflow startet das Playbook" ".github/workflows/terraform.yml" "ansible-playbook"
check_file_contains "k8s-manifests" "Shop und PostgreSQL im Manifest" "k8s/app-deployment.yaml" "kind: StatefulSet"

summary 18
