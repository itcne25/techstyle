#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 21 — Konsolidierung und Übergabe"
check_file_exists "k8s-manifests" "Monitoring-Application vorhanden" "argocd/application-monitoring.yaml"
check_file_exists "k8s-manifests" "TechStyle-Dashboard wird provisioniert" "monitoring/grafana/kustomization.yaml"
check_file_exists "deploy-doc" "Runbook für die Übergabe" "docs/RUNBOOK.md"
check_file_contains "deploy-doc" "End-to-End-Abnahme dokumentiert" "PROTOKOLL.md" "End-to-End"

summary 21
