# Tag 14: Deployment nach AWS

## Ausgangsstand

**Weg A:** Dieses Team-Repository (`main`) wird weitergeführt. Es enthält bereits den Tag-13-Stand mit `Dockerfile`, einem Compose-Stack aus `web` und PostgreSQL-`db` sowie `/healthz`. Es war deshalb kein Wechsel auf einen Musterlösungsbranch nötig. Für den Server kommt `docker-compose.prod.yml` hinzu: Das Webimage wird aus ECR gezogen, statt auf EC2 gebaut zu werden. Der interne Webport bleibt 5001; öffentlich ist Port 80 erreichbar. Tests laufen mit `python -m pip install -r requirements-container.txt pytest` und `python -m pytest tests/ -v`. Das bereits angelegte ECR-Repository heisst `ts/prod-images` statt `techstyle` wie in der Aufgaben-Vorlage. Die vorhandene EC2 heisst `techstyle-ec2` und wurde mit dem Key Pair `labuser` statt `vockey` gestartet.

## Pipeline-Architektur

```mermaid
flowchart LR
    A[Push auf main] --> B[Python-Tests und Container-Smoketest]
    B --> C[Docker-Image bauen und mit Commit-SHA nach ECR pushen]
    C --> D[Per SSH auf EC2: Compose pull und up]
    D --> E[HTTP-Healthcheck auf Port 80]
```

Der Workflow `.github/workflows/deploy-aws.yml` verknüpft die Jobs mit `needs`. Schlagen Tests oder der Container-Smoketest fehl, wird kein Image veröffentlicht. ECR speichert das Image unter `ts/prod-images:<vollständiger Commit-SHA>`; damit ist der ausgerollte Code eindeutig zuordenbar. Bei einem erneut ausgeführten älteren Lauf wird das vorhandene SHA-Image wiederverwendet, weil das Repository unveränderliche Tags verwendet. Der Deployment-Job kopiert nur Compose und eine zur Laufzeit erzeugte `.env` auf EC2, meldet Docker an ECR an und startet den Stack mit `--wait`. Das PostgreSQL-Volume bleibt bei einem Imagewechsel erhalten. Ein lokaler und ein öffentlicher Healthcheck müssen erfolgreich sein, bevor der Lauf grün wird.

## Einmalige Einrichtung im Learner Lab

1. Lab starten, Region `us-east-1` wählen. Das private ECR-Repository `ts/prod-images` ist bereits angelegt.
2. Der Deploy-Workflow sucht nach einer Instanz mit dem EC2-Tag `Name=techstyle-ec2`. Wenn sie gestoppt ist, startet der Workflow sie; wenn keine aktive Instanz existiert, erstellt er automatisch eine Ubuntu-22.04-Instanz (`t3.small`, verschlüsseltes 20-GiB-gp3-Root-Volume) im Default-VPC und installiert Docker Compose. Die Instanz bleibt nach dem Deploy aktiv und verursacht AWS-Kosten. PostgreSQL-Daten liegen auf dem Root-Volume: Wird die Instanz beendet/gelöscht und neu erstellt, werden diese Daten nicht wiederhergestellt.
3. Für eine neue Instanz erstellt der Workflow die Security Group `techstyle-deploy` und erlaubt öffentlich nur TCP 80. SSH wird während des Deploys ausschließlich für die aktuelle GitHub-Runner-IP geöffnet und anschließend wieder geschlossen. Keine anderen Ports öffentlich freigeben. Die AWS-Zugangsdaten brauchen zusätzlich zu den ECR-Rechten: `ec2:DescribeInstances`, `ec2:DescribeInstanceStatus`, `ec2:DescribeImages`, `ec2:DescribeVpcs`, `ec2:DescribeSubnets`, `ec2:DescribeSecurityGroups`, `ec2:DescribeSecurityGroupRules`, `ec2:DescribeKeyPairs`, `ec2:ImportKeyPair`, `ec2:CreateSecurityGroup`, `ec2:CreateTags`, `ec2:CreateNetworkInterface`, `ec2:CreateVolume`, `ec2:AttachVolume`, `ec2:AuthorizeSecurityGroupIngress`, `ec2:RevokeSecurityGroupIngress`, `ec2:RunInstances`, `ec2:StartInstances`, `ec2:GetConsoleOutput` und `ssm:GetParameter`. Der Workflow verwendet die Standard-Ausgangsregeln des Default-VPCs. PostgreSQL bleibt intern; Port 5001 wird nicht öffentlich geöffnet.
4. In **GitHub → Settings → Secrets and variables → Actions** diese Repository-Secrets setzen:

| Secret | Inhalt |
| --- | --- |
| `AWS_ACCESS_KEY_ID` | Learner-Lab-Zugangsdaten aus AWS Details |
| `AWS_SECRET_ACCESS_KEY` | Learner-Lab-Zugangsdaten aus AWS Details |
| `AWS_SESSION_TOKEN` | Learner-Lab-Session-Token |
| `EC2_SSH_PRIVATE_KEY` | Vollständiger Inhalt eines unverschlüsselten SSH-Privatschlüssels für den Ubuntu-Benutzer `ubuntu`; bei automatischer Instanzerstellung importiert der Workflow den dazugehörigen öffentlichen Schlüssel als EC2-Key-Pair |
| `EC2_KNOWN_HOSTS` | Optionaler verifizierter Hostschlüssel für eine bereits vorhandene Instanz, falls die AWS-Konsole keinen Hostschlüssel liefert; bei automatisch erstellten Instanzen wird der Schlüssel über die authentifizierte EC2-Konsole gepinnt |
| `POSTGRES_PASSWORD` | Einmalig erzeugter Hexwert mit 64 Zeichen |
| `SECRET_KEY` | Ein anderer Hexwert mit 64 Zeichen für Flask-Sessions |

Die zwei Hexwerte erzeugt man jeweils mit `python -c "import secrets; print(secrets.token_hex(32))"`. `POSTGRES_PASSWORD` nach dem ersten Start **nicht** ändern: Das vorhandene Datenbank-Volume behält das ursprüngliche Passwort. Private Schlüssel, AWS-Zugangsdaten und `.env` gehören nie in Git.

## Bedienung und Prüfung

Ein Push auf `main` startet den Workflow **Tag 14 - Deployment auf AWS**. Die Anwendungstests und der Compose-Smoke-Test müssen vor der Image-Veröffentlichung erfolgreich sein. Der Deploy-Job meldet GitHub die Umgebung `production` für die DORA-Auswertung. Nach einem grünen Lauf Shop und `/healthz` über die aktuelle öffentliche IPv4-Adresse der Instanz öffnen und das Image mit dem SHA-Tag im ECR-Repository prüfen.

Bei einer neuen Lab-Session die drei `AWS_*`-Secrets erneuern. Eine neue öffentliche IP wird anhand des Instanz-Tags automatisch gefunden. Wird eine gestoppte Instanz gestartet, bleiben ihr Root-Volume und die Daten erhalten. Eine neu erstellte Instanz hat dagegen ein leeres Datenbank-Volume. Für Logs: `ssh -i <PFAD-ZUM-SSH-PRIVATSCHLÜSSEL> ubuntu@<aktuelle-EC2-IP>` und danach `cd ~/techstyle && docker compose --env-file .env -f docker-compose.prod.yml logs --tail 50 web`. Den Zustand zeigt derselbe Befehl mit `ps` statt `logs --tail 50 web`.

Für ein Rollback den erfolgreichen Workflowlauf eines älteren Commits in GitHub Actions mit **Re-run all jobs** erneut ausführen. Der SHA dieses Laufs wird in ECR gefunden und das vorhandene Image auf EC2 ausgerollt. Danach Shop und `/healthz` erneut prüfen. Das ist ein Image-Rollback; Datenbankschema und Daten werden dadurch nicht zurückgesetzt. Für spätere Schemaänderungen braucht es einen separaten Migrations- und Rollback-Plan.

## Nachweise

Die Angaben stammen aus den GitHub-Actions-Läufen und den Prüfungen auf EC2.

- Erster grüner Workflowlauf: [Versuch 3 des Commits `f822899`](https://github.com/itcne25/techstyle/actions/runs/40673898995).
- Zweiter grüner Workflowlauf nach sichtbarer Änderung: [Commit `9d260c1`](https://github.com/itcne25/techstyle/actions/runs/40686928216). Vorher fehlte die Überschrift „TechStyle Collection“, danach war sie auf EC2 sichtbar.
- Dritter erfolgreicher Lauf laut GitHub-API: [Commit `46c7180`](https://github.com/itcne25/techstyle/actions/runs/40689342120).
- ECR-Image-URI des zweiten Laufs: `524744059708.dkr.ecr.us-east-1.amazonaws.com/ts/prod-images:9d260c1efbb7810ec06dac8eab669bfcbe3b4e9b`.
- Shop-URL: <http://13.218.35.147/>; der Shop wurde im Browser geöffnet. `/healthz` antwortete auf EC2 mit `{"status":"ok"}`. Der öffentliche Healthcheck des GitHub-Workflows war erfolgreich.
- Rollback auf `f822899`: **bewusst nicht getestet**; hierfür wird kein erfolgreicher Nachweis beansprucht.

## Ausblick: ECS

Mit ECS würde GitHub Actions nach dem ECR-Push eine neue Task-Definition mit dem SHA-Image registrieren und den ECS-Service aktualisieren. ECS übernimmt Platzierung, Ersatz ausgefallener Tasks und Healthchecks. SSH, manuelles Compose auf EC2 und die lokale `.env` entfallen. Für PostgreSQL wäre dann ein eigenständiger persistenter Dienst wie RDS sinnvoll; das lokale Compose-Volume eines einzelnen Servers wäre keine geeignete dauerhafte ECS-Datenhaltung.
