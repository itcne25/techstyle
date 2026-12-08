#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 16 — DORA-Metriken"
check_file_contains "deploy-stage" "AWS meldet die Produktionsumgebung" ".github/workflows/deploy-aws.yml" "environment: production"
check_file_contains "deploy-doc" "Incident-Formular erfasst die Deployment-SHA" ".github/ISSUE_TEMPLATE/incident.yml" 'Commit-SHA'
check_file_exists "ci-workflow" "Collector vorhanden" "scripts/dora_collect.py"
check_file_exists "ci-workflow" "Auswertung vorhanden" "scripts/dora.py"
check_file_contains "ci-workflow" "DORA-Workflow erzeugt eine Job-Zusammenfassung" ".github/workflows/dora.yml" 'GITHUB_STEP_SUMMARY'
check_file_exists "deploy-doc" "DORA-Definitionen und Auswertung dokumentiert" "DORA.md"

summary 16
