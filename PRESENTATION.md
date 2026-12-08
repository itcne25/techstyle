---
marp: true
theme: default
paginate: true
lang: de-CH
---

# TechStyle

## Vom Flask-Shop zur überprüfbaren Auslieferung

TBZ HF · DevOps Transformation Review · Tag 22

---

# Was heute belegt ist

- Flask und PostgreSQL laufen als Container.
- GitHub Actions veröffentlichte drei geprüfte Images und rollte den Shop auf EC2 aus.
- Die sichtbare Shopänderung und `/healthz` dokumentieren den Betrieb der ausgelieferten Version.

Quelle [AWS-Deployment-Nachweise](DEPLOYMENT.md#nachweise)

---

# Architektur der Auslieferung

**EC2-Pfad** · Git → Tests → ECR → Compose auf AWS EC2 → Healthcheck

**GitOps-Pfad** · Git → Tests und Security-Gate → GHCR → Image-SHA in Helm-Values → Argo CD → MicroK8s auf EC2

Terraform erstellt die AWS-Ressourcen. Ansible installiert und konfiguriert den Cluster. Prometheus und Grafana zeigen die Hostmetriken. Der GitOps-Pfad ist für die Live-Abnahme vorbereitet.

---

# Security im Lieferprozess

- Snyk prüft Abhängigkeiten, Quellcode und Containerimage.
- High- und Critical-Findings aus SCA und SAST blockieren die Image-Veröffentlichung.
- Der Shop schützt Bestellbestätigungen, Admin-Aktionen und gespeicherte Passwörter. Die lokalen Tests belegen diese Änderungen.

Der Snyk-Bericht und der rote Gate-Nachweis werden nach dem ersten reellen Scan ergänzt.

---

# Was die DORA-Daten zeigen

| Metrik | Beobachtung |
| --- | --- |
| Deployment Frequency | 3 erfolgreiche Deployments in 90 Tagen |
| Lead Time | Rund 10 Minuten im Median |
| Change Failure und Rework | 0 % registriert |
| Recovery Time | Kein zugeordnetes geschlossenes Incident-Issue |

Alle drei Auslieferungen fanden am gleichen Tag statt. Die [Auswertung](DORA.md) verlinkt die Läufe und erklärt die Grenzen der Daten.

---

# Live-Demo nach der AWS-Abnahme

1. Grünen Build und SHA-Tag in der Registry zeigen.
2. Änderung des Tags in Git zeigen und Argo CD bei der Synchronisierung beobachten.
3. Shop, `/healthz` und die tatsächlich laufende Image-Version öffnen.
4. Self-Heal und das Grafana-Dashboard mit realen Daten zeigen.

Der aktuelle Nachweisstand steht im [Abnahmeprotokoll](PROTOKOLL.md).

---

# Was wir beim nächsten Mal ändern

- Kleine Änderungen an mehreren Tagen ausliefern und getrennt messen.
- Einen Vorfall und die Wiederherstellung früh in der Testumgebung üben.
- Vor der Übergabe einen Restore-Test und einen Git-Revert mit Healthcheck belegen.

[Final Review](FINAL_REPORT.md) · [Runbook](docs/RUNBOOK.md)
