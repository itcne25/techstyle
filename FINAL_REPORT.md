# TechStyle Final Review

Die Teamarbeit setzt die übernommene Containerlösung mit Flask, Gunicorn und PostgreSQL fort. Für Tag 14 sind erfolgreiche AWS-Auslieferungen belegt. Die Arbeiten für Tag 15–22 ergänzen automatisierte Security-Prüfungen, eine DORA-Auswertung, AWS-Infrastruktur als Code und einen vorbereiteten GitOps-Pfad. Der Betriebsstand der neuen Komponenten steht im [Abnahmeprotokoll](PROTOKOLL.md).

## Architektur und Pipeline

Der belegte AWS-Pfad baut und prüft den Shop, legt ein Image mit Commit-SHA in ECR ab und startet es auf EC2 mit Docker Compose. Der ergänzte Pfad veröffentlicht geprüfte Images auch in GHCR. Terraform und Ansible stellen dafür einen MicroK8s-Cluster in AWS bereit. Argo CD liest das Helm-Chart und die Zielversion aus Git und synchronisiert Web, PostgreSQL und Ingress. Prometheus und Grafana ergänzen den Blick auf die Cluster-Nodes. [Betriebsdokumentation](docs/AWS_KUBERNETES.md)

## Beleglage

- In der AWS-Historie sind drei grüne Deployments am 28. Oktober 2026 bestätigt. Im gewählten 90-Tage-Fenster sind das 0.03 pro Tag bei einer medianen Lead Time von rund zehn Minuten. Ohne gemeldeten Incident lässt sich die Wiederherstellungsdauer nicht bestimmen. [DORA-Auswertung](DORA.md)
- Die lokalen Anwendungstests bestätigen die geschützte Bestellbestätigung, den abgesicherten Admin-Zugriff, die Passwortumstellung und die Healthchecks. Snyk-Läufe, Containervergleich und roter Gate-Beweis stehen aus. [Security-Pitch](PITCH.md)
- Terraform-Validierung und Helm-Lint sind lokal erfolgreich. Der Live-Beleg für AWS-Provisionierung, mindestens zwei Helm-Revisionen, Argo CD, Self-Heal und Monitoring steht aus. [Abnahmeprotokoll](PROTOKOLL.md)

## Reflexionsentwurf für das Team

Die unveränderlichen Image-Tags machen die tatsächlich ausgelieferte Revision überprüfbar. Der Healthcheck lieferte bei den erfolgreichen EC2-Läufen einen sichtbaren Abschluss. Die drei Deployments an einem einzigen Tag liefern noch keine belastbare Aussage über die Lieferfähigkeit im Alltag. Beim nächsten Durchlauf planen wir kleinere Änderungen über mehrere Tage und üben die Wiederherstellung früh. Ein eigener Test-Stack macht es möglich, Prozess und Monitoring mit einem kontrollierten Vorfall zu prüfen. Die Teamreflexion und verbindliche Zuständigkeiten werden in der Retro festgehalten.

## Abschlusspräsentation

Der [Foliensatz](PRESENTATION.md) enthält die Architektur, die realen Messwerte und einen Ablauf für die Live-Demo. Vor der Abnahme werden die noch ausstehenden Artefakte und Screenshots im [Protokoll](PROTOKOLL.md) eingetragen.
