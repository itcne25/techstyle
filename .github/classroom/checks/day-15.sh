#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 15 — DevSecOps"
check_file_contains "ci-workflow" "Snyk SAST und High-Gate" ".github/workflows/security.yml" "snyk code test"
check_file_contains "ci-workflow" "SARIF wird hochgeladen" ".github/workflows/security.yml" "upload-sarif"
check_file_contains "ci-workflow" "AWS-Build wartet auf Security" ".github/workflows/deploy-aws.yml" "needs:.*security"
check_file_contains "container-build" "Containerimage wird gescannt" ".github/workflows/container-scan.yml" "snyk container test"
check_file_exists "deploy-doc" "Security-Pitch vorhanden" "PITCH.md"

summary 15
