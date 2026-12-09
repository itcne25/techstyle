# TechStyle auf AWS mit Kubernetes und Argo CD

Terraform erstellt in AWS eine VPC, ein Subnetz, eine Security Group, eine stabile Ingress-IP und drei Ubuntu-EC2-Instanzen vom Typ `t3.medium`. Ansible entdeckt die Nodes über das Tag `Cluster=techstyle-k8s`, richtet auf einer Control Plane und zwei Workern MicroK8s ein und installiert Argo CD. Der wiederverwendete Cluster deckt die Projektaufträge Tag 18–20 ab. Die separaten Classroom-Praxisaufträge können unabhängig davon durchgeführt werden.

Traefik nimmt HTTP über Host-Port 80 an. Ansible hinterlegt die Elastic IP der Control Plane als Ingress-Adresse, damit Kubernetes und Argo CD denselben aktiven Endpoint melden. Bei einer Aktualisierung wird pro Node zuerst der alte Traefik-Pod entfernt, damit der Host-Port für den Ersatz frei wird.

## Voraussetzungen

- AWS-Zugang und Berechtigungen für EC2, S3 und den authentifizierten EC2-Konsolenabruf. Im Learner Lab müssen temporäre Zugangsdaten bei jeder neuen Sitzung aktualisiert werden.
- S3-Bucket mit Versionierung, serverseitiger Verschlüsselung und blockiertem öffentlichem Zugriff. Der Terraform-Pfad lautet `techstyle/kubernetes/terraform.tfstate`, mit S3-Locking. Der Bucket liegt ausserhalb des Cluster-Stacks und bleibt bei dessen Löschung erhalten.
- Repository-Secrets `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `SSH_PUBLIC_KEY` und `SSH_PRIVATE_KEY`. Zuständige Person und Runner verwenden separate lokale SSH-Key-Dateien, falls für beide getrennte Schlüssel im Betrieb eingerichtet werden.
- Repository-Variablen `TF_STATE_BUCKET` und `K8S_OPERATOR_CIDR` mit der öffentlichen IPv4 des Operators als `/32`. Optional `K8S_AWS_REGION`, `TF_STATE_REGION` und nach dem ersten akzeptierten Plan `K8S_AMI_ID` setzen. Die voreingestellte Region ist `us-east-1`. Bei lokaler Nutzung in einer anderen Region `regions` in der Inventardatei entsprechend setzen.

## Tag 18 · Cluster bereitstellen

Unter Actions **AWS Kubernetes Infrastructure** auf `main` zunächst mit `apply=false` starten. Den Plan prüfen, dann mit `apply=true` starten. Der Workflow fügt dem Runner für die Konfiguration vorübergehend SSH-Zugriff hinzu, übernimmt die Host-Keys aus der AWS-Konsole und entfernt die Runner-Regel anschliessend. Der Operator erreicht SSH und HTTP von seiner angegebenen IPv4. Die Kubernetes-API bleibt im VPC.

Für einen lokalen Plan `terraform/backend.conf.example` nach `terraform/backend.conf` und `terraform/terraform.tfvars.example` nach `terraform/terraform.tfvars` kopieren und ausfüllen. `terraform -chdir=terraform init -backend-config=backend.conf` und `terraform -chdir=terraform plan` verwenden. Nach einem lokalen Apply die SSH-Pins aus dem authentifizierten Konsolen-Output abfragen und mit dem dynamischen Ansible-Inventar konfigurieren:

```bash
terraform -chdir=terraform output -json nodes | python scripts/ec2_known_hosts.py
ansible-galaxy collection install -r ansible/requirements.yml
ansible-inventory -i ansible/inventory.aws_ec2.yml --graph
ansible-playbook -i ansible/inventory.aws_ec2.yml --private-key "$SSH_KEY" ansible/cluster.yml
```

Die Ausgabe des ersten Befehls gehört in die vertrauenswürdige `known_hosts`-Datei des Operators. Terraform, Ansible und Boto3 müssen auf dem ausführenden Rechner installiert sein. Die Steuerung läuft auf der Control Plane mit `sudo microk8s kubectl` oder über eine dort abgesicherte Kubeconfig. Kubeconfig und SSH-Schlüssel enthalten Zugangsdaten.

Für das rohe Manifest ein veröffentlichtes Image auswählen und den Laufzeit-Secret wie unten anlegen. Die Referenz `ghcr.io/itcne25/techstyle:replace-with-published-sha` in `k8s/app-deployment.yaml` durch das Image ersetzen und mit `kubectl -n techstyle apply -f -` einlesen. Für ein privates Image `spec.template.spec.imagePullSecrets` im Web-Deployment ergänzen. Vor dem Wechsel zum Chart das Deployment, StatefulSet und die Services des Manifests entfernen. PVC und Laufzeit-Secret im Namespace behalten. Der gleiche Release-Name verbindet den erhaltenen Claim mit dem neuen StatefulSet.

## Tag 19 · Helm und Ingress

Der Container-Workflow veröffentlicht nach erfolgreichen Anwendungstests und dem Compose-Smoke-Test `ghcr.io/itcne25/techstyle:sha-<commit>`. Die Registry muss das Image lesbar machen. Bei privaten Images `image.pullSecrets` auf ein vorhandenes Registry-Secret im Namespace setzen. Zwei vorhandene SHA-Tags für die Helm-Historie auswählen. Den Ingress-Host `techstyle.<CONTROL_IP>.nip.io` mit der Elastic IP aus `terraform -chdir=terraform output -raw control_ip` bilden.

Die AWS-Lab-Demo bezieht das Image aus der privaten ECR-Registry `techstyle-k8s` und verwendet [values-aws-lab.yaml](../charts/techstyle/values-aws-lab.yaml). Dazu `techstyle-ecr` als `kubernetes.io/dockerconfigjson` im Namespace `techstyle` hinterlegen. ECR-Anmeldetokens laufen nach 12 Stunden ab. Vor späteren Pulls den Secret mit einem frischen Token aktualisieren. Die Produktionsvorlage bleibt auf das GHCR-Image ausgelegt.

Einmalig pro Umgebung einen unabhängigen Laufzeit-Secret erstellen. Das PostgreSQL-Passwort ist hexadezimal, damit es im `DATABASE_URL` unverändert verwendet werden kann. Dateien in einem privaten temporären Verzeichnis verhindern Shell-Argumente mit Secrets.

```bash
umask 077
tmp=$(mktemp -d)
openssl rand -hex 32 | tr -d '\n' > "$tmp/POSTGRES_PASSWORD"
openssl rand -hex 32 | tr -d '\n' > "$tmp/SECRET_KEY"
kubectl create namespace techstyle --dry-run=client -o yaml | kubectl apply -f -
kubectl -n techstyle create secret generic techstyle-runtime --from-file="$tmp"
rm -f "$tmp/POSTGRES_PASSWORD" "$tmp/SECRET_KEY"
rmdir "$tmp"
```

Nur beim erstmaligen Anlegen verwenden. Bei befülltem PostgreSQL-Volume Passwortwechsel zuerst in PostgreSQL und anschliessend im Secret durchführen.

```bash
helm lint charts/techstyle --set-string image.tag="$TAG"
helm upgrade --install techstyle charts/techstyle -n techstyle \
  --set-string image.tag="$TAG" --set ingress.enabled=true \
  --set-string ingress.host="$SHOP_HOST" --wait --timeout 5m
kubectl -n techstyle rollout status deployment/techstyle-web --timeout=5m
curl -fsS "http://$SHOP_HOST/healthz"
helm history techstyle -n techstyle
```

Nach einem zweiten Upgrade die Helm-Historie und den Shop im Browser als Nachweis erfassen. Die Kubernetes-Datenbank nutzt lokales Hostpath-Storage des Labs. Ein Node-Verlust kann den Datenbankbetrieb unterbrechen und erfordert die Wiederherstellung aus einem Backup.

Der öffentliche HTTP-Katalog verwendet den AWS-DNS-Namen der Control Plane und stellt Startseite, Produktseiten, statische Dateien und `/healthz` bereit. Der Lab-Host mit Warenkorb, Checkout und Admin erlaubt `ingress.catalog.operatorCIDR` sowie die Adressen in `ingress.catalog.additionalOperatorCIDRs`. Die erste Adresse muss mit `operator_cidr` in Terraform übereinstimmen. Wechselnde Betreiberadressen können im Lab über die Root-Application als Helm-Parameter `ingress.catalog.additionalOperatorCIDRs[0]` für die Child-Application `techstyle` gesetzt werden. Jede IPv4-Adresse wird als `/32` eingetragen und gilt für HTTP am Lab-Host. Argo CD und Monitoring sind über SSH-Tunnel erreichbar.

Bei einer bestehenden Installation zuerst den Ingress und die Middleware über Argo CD synchronisieren. Danach den Terraform-Plan anwenden, der die öffentliche HTTP-Security-Group ausschliesslich der Control Plane zuordnet.

## Tag 20 · Übergabe an Argo CD

Den zuletzt geprüften Tag und den Ingress-Host in `charts/techstyle/values-production.yaml` auf `main` committen. Bei privatem GitHub-Repo ein Argo-CD-Repository-Secret mit Leserecht einrichten. Vor der Übergabe DB sichern, dann `helm uninstall techstyle -n techstyle` ausführen. Der Namespace, der Laufzeit-Secret und der StatefulSet-Claim bleiben erhalten. Erwartet wird eine kurze Unterbrechung, bis Argo CD den Stack neu erstellt.

```bash
kubectl apply -f argocd/application-techstyle.yaml
kubectl -n argocd get application techstyle
kubectl -n techstyle get deployment,statefulset,pvc,ingress
curl -fsS "http://$SHOP_HOST/healthz"
```

Nach `Synced` und `Healthy` einen neuen veröffentlichten Tag ausschliesslich in Git eintragen. Git-SHA, Container-Image und erfolgreichen Healthcheck protokollieren. Für den Self-Heal-Nachweis die Replikazahl des Web-Deployments kurz ändern und beobachten, wie Argo CD sie auf den Git-Wert zurücksetzt. Die Argo-CD-UI erreicht der Operator per SSH-Tunnel zur Control Plane und `kubectl -n argocd port-forward svc/argocd-server 8080:443`.

### App of Apps im AWS Learner Lab

Die Root-Application `techstyle-root` liest die Kustomize-Konfiguration in `argocd/` von `main`. Sie verwaltet die beiden Applications `techstyle` und `techstyle-monitoring`. Kustomize setzt für den Shop `values-aws-lab.yaml`. Eine bestehende Application `techstyle` wird über ihren Namen übernommen und behält ihren Namespace und Release-Namen.

Vor dem Bootstrap im Namespace `techstyle` die Secrets `techstyle-runtime` und `techstyle-ecr` einrichten. Im Namespace `monitoring` den Secret `techstyle-grafana-admin` mit `admin-user` und `admin-password` anlegen. Dann einmalig die Root-Application anwenden und danach Änderungen an den Child-Applications über Git pflegen.

```bash
kubectl kustomize argocd
kubectl apply -f argocd/application-root.yaml
kubectl -n argocd get applications
```

**Test und Produktion** verwenden im Lab getrennte Namespaces (`techstyle-test`, `techstyle`) und separate Argo Applications mit demselben API-Server. `values-test.yaml` würde einen Vorab-SHA, einen separaten DNS-Namen und kleine Ressourcengrenzen setzen. Produktionswerte geben einen geprüften SHA, produktives TLS, passende Replikazahl und gesicherte Datenhaltung vor. Für einen Shop mit realen Kundendaten ist ein eigener Produktionscluster mit eigener AWS-Kontogrenze vorgesehen.

## Tag 21 · Monitoring und Übergabe

Die Child-Application `techstyle-monitoring` installiert Prometheus, Node Exporter und Grafana. Grafana bekommt das vorhandene TechStyle-Hostdashboard automatisch als ConfigMap. Über `kubectl -n monitoring port-forward svc/techstyle-monitoring-grafana 3000:80` öffnen. Im Dashboard CPU, RAM, Root-Dateisystem und Exporter-Erreichbarkeit mit echten Daten prüfen. Prometheus-Daten bleiben im Lab für bis zu 48 Stunden und bis zu 1 GB pro Pod verfügbar. Für dauerhafte Aufbewahrung Monitoring-Storage ergänzen.

Den End-to-End-Beleg mit demselben Image-SHA in Registry, Git und laufendem Pod sowie erfolgreichem Ingress-Healthcheck erfassen. Vor einem Produktionswechsel gehören TLS, abgesicherte Secrets, ein Restore-Test, längerfristiges Monitoring und eine Übergabe mit Zuständigkeiten auf die Arbeitsliste. Das [Runbook](RUNBOOK.md) enthält die Störungs- und Rollback-Schritte.
