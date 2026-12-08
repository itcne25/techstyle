#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 17 — Konsolidierung und Retrospektive"
check_file_contains "deploy-doc" "Projektlücken dokumentiert" "docs/PROJECT_AUDIT_DAYS_01_12.md" "Rückstände"
check_file_exists "deploy-doc" "Team-Retro vorbereitet" "docs/RETRO_TAG_17.md"
check_file_contains "deploy-doc" "DORA-Massnahme vorgeschlagen" "DORA.md" "Vorschlag für die Retro"

summary 17
