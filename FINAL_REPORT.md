# TechStyle Final Review

Die Teamarbeit setzt die übernommene Containerlösung mit Flask, Gunicorn und PostgreSQL fort. Auf den belegten EC2-Rollouts von Tag 14 baut jetzt ein zweiter AWS-Pfad mit Terraform, MicroK8s und Argo CD auf. Der Lab-Shop wurde per Git aktualisiert, und Prometheus erfasste Messwerte aller drei Nodes. Der Betriebsstand steht im [Abnahmeprotokoll](PROTOKOLL.md).

## Architektur und Pipeline

Der EC2-Compose-Pfad baut und prüft den Shop, legt ein Image mit Commit-SHA in ECR ab und startet es auf EC2. Terraform und Ansible stellten einen MicroK8s-Cluster bereit. Argo CD las dessen Helm-Chart und Image-Tag aus Git und synchronisierte Web, PostgreSQL und Ingress. Im Lab stammte das Image aus einer privaten ECR-Registry. Der GHCR-Workflow ist für den Zielbetrieb vorbereitet. [Betriebsdokumentation](docs/AWS_KUBERNETES.md)

## Beleglage

- In der AWS-Historie sind drei grüne Deployments am 28. Oktober 2026 bestätigt. Im gewählten 90-Tage-Fenster sind das 0.03 pro Tag bei einer medianen Lead Time von rund zehn Minuten. Ohne gemeldeten Incident lässt sich die Wiederherstellungsdauer nicht bestimmen. [DORA-Auswertung](DORA.md)
- Acht Anwendungstests und der Compose-Smoke-Test mit PostgreSQL waren erfolgreich. Der ECR-Basisscan meldete 13 High-Findings für das Debian-Image und keine Findings für den Alpine-Kandidaten. Snyk benötigt ein gültiges `SNYK_TOKEN` für den Scan und den Finding-basierten Gate-Nachweis. [Security-Pitch](PITCH.md)
- Terraform und Ansible stellten drei AWS-Nodes bereit. Die Demo belegt zwei Helm-Revisionen, `Synced/Healthy`, Self-Heal, das neue Image aus Git und echte Grafana-Messwerte. Der kurze Ingress-Timeout während des Wechsels ist erfasst. [Abnahmeprotokoll](PROTOKOLL.md)

## Reflexionsentwurf für das Team

Die unveränderlichen Image-Tags machen die tatsächlich ausgelieferte Revision überprüfbar. Der Healthcheck lieferte bei den erfolgreichen EC2-Läufen einen sichtbaren Abschluss. Die drei Deployments an einem einzigen Tag liefern noch keine belastbare Aussage über die Lieferfähigkeit im Alltag. Beim nächsten Durchlauf planen wir kleinere Änderungen über mehrere Tage und üben die Wiederherstellung früh. Ein eigener Test-Stack macht es möglich, Prozess und Monitoring mit einem kontrollierten Vorfall zu prüfen. Die Teamreflexion und verbindliche Zuständigkeiten werden in der Retro festgehalten.

## Abschlusspräsentation

Der [Foliensatz](PRESENTATION.md) enthält Architektur, Messwerte und den Ablauf der Live-Demo. Die lokal exportierte Präsentation ergänzt die Screenshots. Die AWS-Arbeit und die offenen Team- und Security-Nachweise lassen sich im [Projekt-PR](https://github.com/itcne25/techstyle/pull/1) prüfen.
