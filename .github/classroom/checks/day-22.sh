#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 22 — Final Review"
check_file_exists "deploy-doc" "Folien vorbereitet" "PRESENTATION.md"
check_file_contains "deploy-doc" "Final Review mit Reflexionsentwurf" "FINAL_REPORT.md" "Reflexionsentwurf"
check_file_exists "deploy-doc" "Abnahmen nachvollziehbar" "PROTOKOLL.md"

summary 22
