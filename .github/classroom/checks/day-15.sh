#!/bin/bash
source .github/classroom/grade.sh

echo "🔍 Prüfe Tag 15 — DevSecOps"
echo "Die Strukturchecks prüfen die vorhandene Shop-Härtung und den dokumentierten ECR-Vergleich."
check_file_contains "testing" "Migration früherer Passwörter wird getestet" "tests/integration/test_workflow.py" "test_legacy_password_is_upgraded_after_login"
check_file_contains "testing" "Admin-Formulare werden im Test geschützt" "tests/test_container_database.py" "csrf_token"
check_file_contains "deploy-doc" "ECR-Basisscan im Security-Pitch dokumentiert" "PITCH.md" "ECR-Basisscan"

summary 15
