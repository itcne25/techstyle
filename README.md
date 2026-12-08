# TechStyle

TechStyle ist ein Flask-Demoshop für das TBZ-DevOps-Projekt. Die übernommene Tag-13-Containerlösung läuft seit Tag 14 nachweislich auf AWS EC2. Die Projektarbeit für Tag 15–22 ergänzt Security, DORA sowie einen vorbereiteten AWS-Kubernetes- und GitOps-Pfad. Der [Projektabgleich für Tag 1–12](docs/PROJECT_AUDIT_DAYS_01_12.md) und das [Abnahmeprotokoll für Kubernetes](PROTOKOLL.md) dokumentieren die Beleglage.

## Aktueller Aufbau

- `app.py`, `database.py`, `templates/`, `static/`: Shop und HTTP-Endpunkt `/healthz`.
- `Dockerfile`, `docker-compose.yml`: lokaler Stack mit Flask/Gunicorn und PostgreSQL.
- `docker-compose.prod.yml`, `.github/workflows/deploy-aws.yml`: Deployment nach ECR und EC2 bei Push auf `main`.
- `tests/`, `.github/workflows/ci.yml`: Anwendungstests, Linting und Paket-Build.
- `.github/workflows/security.yml`, `.github/workflows/container-scan.yml`: Snyk-Prüfungen für Abhängigkeiten, Quellcode und Containerimage.
- `terraform/`, `ansible/`, `charts/techstyle/`, `argocd/`: AWS-Cluster und GitOps-Konfiguration.
- `.github/classroom/`: übernommene Kurschecks; sie sind keine vollständige Abnahme des laufenden Cloud-Dienstes.

## Lokal starten

Voraussetzung: Docker Engine bzw. Docker Desktop mit Compose v2.

```bash
cp .env.container.example .env.container
# POSTGRES_PASSWORD und SECRET_KEY in .env.container setzen
docker compose --env-file .env.container up --build -d --wait
```

Danach den Shop unter <http://localhost:5001/> und den Healthcheck unter <http://localhost:5001/healthz> öffnen. Zum Beenden: `docker compose --env-file .env.container down`. Das benannte Datenbank-Volume bleibt dabei erhalten.

Ohne Container starten `./run_dev.sh` (macOS/Linux) oder `powershell -ExecutionPolicy Bypass -File .\run_dev.ps1` (Windows) die SQLite-Entwicklungsvariante. Dafür sind Python 3.11 oder neuer und die lokalen Abhängigkeiten erforderlich.

## Prüfen und deployen

```bash
python -m pip install -r requirements-container.txt pytest
python -m pytest tests/ -v
```

Der aktuelle Cloud-Deploy läuft über [Tag-14-GitHub-Actions](.github/workflows/deploy-aws.yml), nachdem die in [DEPLOYMENT.md](DEPLOYMENT.md) genannten Secrets und AWS-Ressourcen bereitstehen. Ein Push auf `main` testet den Stack, veröffentlicht ein Image mit Commit-SHA in ECR und aktualisiert EC2. Frühere Deploy-Beispiele stehen im [Archiv](docs/archive/README.md).

Für Tag 18–21 stehen die Einrichtung und die Schritte zur Übergabe an Argo CD in [AWS Kubernetes](docs/AWS_KUBERNETES.md). Beide AWS-Pfade verwenden getrennte Ressourcen. Die Kubernetes-Version wird über die SHA-Tags in den Helm-Values gewählt.

## Projektdokumentation

- [Tag 1–12: Projektabgleich und Aufräum-Entscheidungen](docs/PROJECT_AUDIT_DAYS_01_12.md)
- [Dokumentationsverzeichnis](docs/README.md) und [Pipeline-Überblick](docs/PIPELINE.md)
- [Tag 13: Containerisierung](docs/DAY_13_COMPLETION.md)
- [Tag 14: AWS-Deployment und Nachweise](DEPLOYMENT.md)
- [Tag 15: Security-Pitch](PITCH.md)
- [Tag 16: DORA-Auswertung](DORA.md)
- [Tag 17: Retro-Vorbereitung](docs/RETRO_TAG_17.md)
- [Tag 18–21: Abnahmeprotokoll](PROTOKOLL.md) und [Runbook](docs/RUNBOOK.md)
- [Tag 22: Abschlusspräsentation](PRESENTATION.md) und [Final Review](FINAL_REPORT.md)
- [AI-Review aus Tag 12](AI_INTEGRATION.md)
- [Beitrags- und Commit-Regeln](CONTRIBUTING.md)

Der Admin-Bereich ist standardmässig deaktiviert. Für die lokale Übung kann `ADMIN_PASSWORD` in `.env.container` gesetzt werden. Die Anmeldung erfolgt als `admin` mit diesem Passwort. Der Tag-14-Stack verwendet HTTP. Im Lab nur Demodaten verwenden.
