# Protokoll Tag 18–21

| Abnahme | Nachweis | Stand |
| --- | --- | --- |
| Tag 18 · Terraform und Ansible | AWS-Plan, Apply-Lauf, S3-State mit Lock, dynamisches Inventar und drei `Ready`-Nodes | Terraform lokal validiert. AWS-Lauf ausstehend. |
| Tag 18 · Kubernetes-Manifeste | Deployments, Services, StatefulSet und gebundener PVC aus dem Tag-18-Manifest | Manifest aus Helm gerendert. Cluster-Ausgabe ausstehend. |
| Tag 19 · Helm und Ingress | `helm lint`, zwei Revisionen in `helm history`, Screenshot des Shops | Helm-Lint lokal bestanden. Revisionen und Screenshot ausstehend. |
| Tag 20 · GitOps | `Synced` und `Healthy`, Git-Commit mit neuem SHA, `/healthz`, Self-Heal | Application und Prüfablauf vorbereitet. Live-Nachweise ausstehend. |
| Tag 21 · Monitoring | Grafana-Screenshot mit Messwerten und Prometheus-Targets | Dashboard-Provisionierung konfiguriert. Messwerte ausstehend. |
| Tag 21 · End-to-End | Derselbe Image-SHA in Registry, Werte-Datei und Pods, verifizierter Healthcheck | AWS-Compose-Rollouts von Tag 14 belegt. Argo-CD-End-to-End-Test ausstehend. |

Die Architektur-Entscheidungen, Befehle und die Trennung von Test und Produktion stehen in [AWS Kubernetes](docs/AWS_KUBERNETES.md). Die Störungsbehandlung und der Git-Rollback stehen im [Runbook](docs/RUNBOOK.md).
