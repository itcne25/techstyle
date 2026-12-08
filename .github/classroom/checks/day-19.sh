#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 19 — Kubernetes und Helm"
check_file_exists "helm-chart" "TechStyle Helm-Chart vorhanden" "charts/techstyle/Chart.yaml"
check_file_contains "helm-chart" "Image-Repository als Wert" "charts/techstyle/values.yaml" "repository:"
check_file_contains "k8s-manifests" "Web-Liveness konfiguriert" "charts/techstyle/templates/web.yaml" "livenessProbe:"
check_file_contains "k8s-manifests" "Ingress vorhanden" "charts/techstyle/templates/ingress.yaml" "kind: Ingress"
check_file_exists "deploy-doc" "Abnahmeprotokoll vorhanden" "PROTOKOLL.md"

summary 19
