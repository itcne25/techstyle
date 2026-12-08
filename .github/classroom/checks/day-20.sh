#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 20 — Argo CD"
check_file_contains "k8s-manifests" "TechStyle Application vorhanden" "argocd/application-techstyle.yaml" "kind: Application"
check_file_contains "k8s-manifests" "Self-Heal im automatischen Sync aktiv" "argocd/application-techstyle.yaml" "selfHeal: true"
check_file_contains "deploy-doc" "Git-Rollback im Runbook" "docs/RUNBOOK.md" "git revert"
check_file_contains "deploy-doc" "Test und Produktion beschrieben" "docs/AWS_KUBERNETES.md" "Test und Produktion"

summary 20
