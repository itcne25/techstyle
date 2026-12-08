# Protokoll Tag 18–21

| Abnahme | Nachweis | Stand |
| --- | --- | --- |
| Tag 18 · Terraform und Ansible | AWS-Plan, Apply, versionierter S3-State mit Lock und dynamisches Inventar | Terraform legte 15 Ressourcen an. Ansible konfigurierte die Control Plane und zwei Worker ohne Fehler. Alle drei Nodes waren bereit. |
| Tag 18 · Kubernetes-Manifeste | Deployment, Services, StatefulSet und gebundener PVC aus dem Tag-18-Manifest | Web und Datenbank waren `1/1` bereit. Der PVC blieb beim Wechsel zu Helm gebunden. |
| Tag 19 · Helm und Ingress | `helm lint`, zwei Revisionen in `helm history`, Screenshot des Shops | Helm-Lint bestanden. `/healthz` lieferte `{"status":"ok"}` über Ingress. |
| Tag 20 · GitOps | `Synced` und `Healthy`, Git-Commit mit neuem SHA, `/healthz`, Self-Heal | Argo CD übernahm das Helm-Release mit der bestehenden Datenbank. Eine manuelle Skalierung von einer auf zwei Replikas wurde auf den Git-Wert eins zurückgesetzt. |
| Tag 21 · Monitoring | Grafana-Screenshot mit Messwerten und Prometheus-Targets | Drei Node-Exporter lieferten `up = 1`. Grafana zeigte Hostmetriken aus dem AWS-Cluster. |
| Tag 21 · End-to-End | Git → Argo CD → laufendes Image → Ingress | Der Commit änderte ausschliesslich den Image-Tag. Argo CD synchronisierte die Alpine-Version aus ECR. Ein erster Ingress-Aufruf lief beim Wechsel ins Timeout. Die folgenden Aufrufe lieferten HTTP 200 und `{"status":"ok"}`. |

Ein zweiter Terraform-Plan meldete nach dem AWS-Apply keine Änderungen. Die Screenshots und die zugehörigen Konsolenausgaben liegen in der lokalen Abnahmemappe `.venv/aws-lab/ABNAHME_LOKAL.md`.

Die Architektur-Entscheidungen, Befehle und die Trennung von Test und Produktion stehen in [AWS Kubernetes](docs/AWS_KUBERNETES.md). Die Störungsbehandlung und der Git-Rollback stehen im [Runbook](docs/RUNBOOK.md).
