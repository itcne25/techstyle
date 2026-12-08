# TechStyle Runbook

## Störung eingrenzen

1. Zeitpunkt, betroffene URL, Git-SHA und Kundenauswirkung festhalten. `/healthz` über den Ingress abrufen. Ein fehlerfreier Aufruf bestätigt Webserver und Datenbankzugriff.
2. `kubectl -n argocd get application techstyle` und `kubectl -n techstyle get deploy,pods,svc,ingress,pvc` prüfen. Bei fehlender Synchronisierung die Argo-Sync-Ausgabe und die Git-Revision prüfen. Bei `ImagePullBackOff` den SHA-Tag und die GHCR-Berechtigung prüfen.
3. `kubectl -n techstyle describe pod <pod>` und `kubectl -n techstyle logs deploy/techstyle-web --tail=100` verwenden. Bei Datenbankfehlern `kubectl -n techstyle logs statefulset/techstyle-db --tail=100` und PVC-Bindung kontrollieren. Das Host-Dashboard hilft bei Fehlern durch Speicher- oder CPU-Druck.
4. Bei einem durch eine Auslieferung verursachten Vorfall das Incident-Formular verwenden und den betroffenen Commit eintragen. Beim Fix `Fixes #Nummer` in die Commit-Nachricht übernehmen. Erst nach Bestätigung der Wiederherstellung schliessen.

## Argo-CD-Rollback

1. Den letzten Git-Commit mit gesundem Deployment und das zugehörige Image in GHCR identifizieren.
2. Den fehlerhaften Werte-Commit mit `git revert <sha>` zurücknehmen und die Änderung über `main` liefern. Bei zusammengefassten Änderungen einen gezielten PR mit dem letzten geprüften SHA-Tag erstellen.
3. `Synced` und `Healthy` in Argo CD abwarten. Den Image-Tag per `kubectl -n techstyle get deployment techstyle-web -o jsonpath='{.spec.template.spec.containers[0].image}'` prüfen. Shop und `/healthz` aufrufen.
4. Das Wiederherstellungsdatum im Incident-Issue dokumentieren. Ein Image-Rollback ändert keine Daten. Für inkompatible Schemaänderungen das zum Release gehörende Backup- und Restore-Verfahren anwenden.

Für den EC2-Compose-Pfad gilt der Ablauf in [DEPLOYMENT.md](../DEPLOYMENT.md#bedienung-und-prüfung). Die AWS-Deployment-Messung in [DORA.md](../DORA.md) bezieht sich auf diesen Pfad, bis eine Argo-CD-Produktionsmessung belegt ist.

## Daten sichern und Lab pausieren

Vor einer Infrastrukturänderung PostgreSQL mit `pg_dump` sichern und die Sicherung verschlüsselt ausserhalb des Clusters ablegen. Für einen sicheren Test in ein getrenntes PostgreSQL-Ziel mit passender Major-Version wiederherstellen und Anwendung sowie Datensätze prüfen. Bei einer ruhenden Lab-Sitzung die Instanzen stoppen. Die Elastic IP und Volumes können weiterhin Kosten verursachen. Einen endgültigen Terraform-Teardown erst nach der Backup-Prüfung und Abschlussabnahme ausführen. Die S3-State-Versionen behalten.
