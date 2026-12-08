---
marp: true
theme: default
paginate: true
lang: de-CH
---

<style>
section {
  background: #f5f7fc;
  color: #1d2740;
  font-family: 'Segoe UI', Arial, sans-serif;
  font-size: 30px;
  padding: 48px 64px;
}
section h1 { color: #192645; font-size: 56px; }
section h2 { color: #43577e; font-size: 36px; }
section strong { color: #a81535; }
section.lead { background: #192645; color: #edf1ff; }
section.lead h1 { color: #ffffff; font-size: 78px; }
section.lead h2 { color: #d2defb; }
</style>

<!-- _class: lead -->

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

Terraform erstellt die AWS-Ressourcen. Ansible installiert und konfiguriert den Cluster. Prometheus und Grafana zeigen die Hostmetriken.

Im AWS Learner Lab lief der Shop mit drei MicroK8s-Nodes, Ingress über die Elastic IP und SHA-Images aus der privaten ECR-Registry.

---

# Security im Lieferprozess

- Die Pipeline verwendet Snyk für Abhängigkeiten, Quellcode und Containerimage.
- High- und Critical-Findings aus SCA und SAST blockieren die Image-Veröffentlichung.
- Der Shop schützt Bestellbestätigungen, Admin-Aktionen und gespeicherte Passwörter. Die lokalen Tests belegen diese Änderungen.

**ECR-Vergleich:** 13 High-Findings im Debian-Image, leere Ergebnisliste für den Alpine-Kandidaten. Snyk-Scan und Finding-basierter Gate-Nachweis benötigen ein gültiges Token.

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

# GitOps im AWS Lab

Der Git-Commit änderte den Image-Tag. Argo CD rollte die neue Version aus und stellte nach einer manuellen Skalierung die Replikazahl aus Git wieder her.

- Shop und Monitoring meldeten `Synced` und `Healthy`.
- Der laufende Pod verwendete denselben Digest wie das ECR-Image.
- Der Ingress-Healthcheck war nach dem Wechsel erfolgreich.

---

# Monitoring auf drei Nodes

- Prometheus erfasste CPU, Arbeitsspeicher und Root-Dateisystem.
- Grafana zeigte die Messreihen der drei EC2-Nodes.
- Alle drei Node-Exporter lieferten `up = 1`.

Die Screenshots stehen in der lokalen Abnahmemappe. [Abnahmeprotokoll](PROTOKOLL.md)

---

# Was wir beim nächsten Mal ändern

- Kleine Änderungen an mehreren Tagen ausliefern und getrennt messen.
- Einen Vorfall und die Wiederherstellung früh in der Testumgebung üben.
- Vor der Übergabe einen Restore-Test und einen Git-Revert mit Healthcheck belegen.

[Final Review](FINAL_REPORT.md) · [Runbook](docs/RUNBOOK.md)
