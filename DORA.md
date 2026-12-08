# DORA-Metriken für TechStyle

## Definitionen

- **Deployment** ist ein erfolgreicher Lauf von `deploy-aws.yml` auf `main`. Der Workflow endet nach dem öffentlichen Healthcheck. Branch-Builds, ein reiner Wechsel eines Feature Flags und eine Staging-Auslieferung zählen ausserhalb dieser Messung.
- **Fehlgeschlagenes Deployment** ist eine ausgelieferte Änderung, die einen unmittelbaren Eingriff erfordert. Das Issue-Label `incident` und die Commit-SHA im Incident-Formular ordnen den Vorfall zu. Ein automatischer Rollback gilt als Eingriff. Ein reiner AWS-Ausfall wird als Betriebsereignis behandelt.
- **Lead Time** läuft vom ältesten neuen Commit bis zum Abschluss des Deployments. Wenn die vorherige Revision fehlt oder kein Vergleich möglich ist, beginnt sie am Head-Commit. Eine Auslieferung ergibt einen Messwert.
- **Recovery Time** läuft bis zur Schliessung des zugeordneten Incident-Issues. Das Team schliesst es nach der verifizierten Wiederherstellung. Offene Vorfälle haben keinen Recovery-Messwert.
- **Rework** ist ein erfolgreiches Deployment, dessen Head-Commit ein Incident via `Fixes #Nummer`, `Closes #Nummer` oder `Resolves #Nummer` referenziert.

## Messwerte vom 8. Dezember 2026

Die GitHub-API lieferte im 90-Tage-Fenster drei erfolgreiche AWS-Deployments. Die Auswahl umfasst die belegten Oktober-Läufe [40673898995](https://github.com/itcne25/techstyle/actions/runs/40673898995), [40686928216](https://github.com/itcne25/techstyle/actions/runs/40686928216) und [40689342120](https://github.com/itcne25/techstyle/actions/runs/40689342120). Die Auswertung lief lokal und im [grünen DORA-Workflow des Projekt-PRs](https://github.com/itcne25/techstyle/actions/runs/48103374329). Der GitHub-Lauf enthält die Metriktabelle und das Deployment-CSV.

| Metrik | Wert | Kursskala |
| --- | ---: | --- |
| Deployment Frequency | 0.03 pro Tag (3 in 90 Tagen) | Mittel |
| Lead Time for Changes | 0.17 h (Median, rund 10 min) | Elite |
| Change Failure Rate | 0.00 % registriert | Elite |
| Failed Deployment Recovery Time | Kein geschlossenes Incident-Issue zugeordnet | – |
| Rework Rate | 0.00 % registriert | – |

## Grenzen der Daten

Im 28-Tage-Standardfenster liegt keiner der drei AWS-Läufe. Die 90-Tage-Auswertung enthält einen einzigen Liefertag und drei Deployments. Fehlende Incident-Issues begrenzen die Aussagekraft von Fehlerrate und Rework. Der Workflow-Timestamp `updated_at` und der Issue-Abschluss sind Näherungen für Deployment und Wiederherstellung. Re-Runs können den Zeitstempel aktualisieren. Die Kursübung mit mindestens vier Auslieferungen, einem protokollierten Vorfall und einem Hotfix steht aus. `ci.yml` kann als klar benannter CI-Ersatz gemessen werden, wenn das Lab ruht.

## Vorschlag für die Retro

| Metrik | Fähigkeit | Massnahme | Erfolgsmessung |
| --- | --- | --- | --- |
| Deployment Frequency | Kleine Änderungen verlässlich ausliefern | Vier kleine PRs getrennt ausliefern und jeweils `/healthz` verifizieren | Vier erfolgreiche Deployments an mindestens zwei Liefertagen in 28 Tagen |

Vor der Umstellung der Messquelle auf Argo CD muss für jede gesunde Synchronisierung die produktive Git-Revision mit Zeitstempel erfasst werden. CI-Läufe dürfen als Produktionsmessung verwendet werden, wenn ihr dokumentiertes Ende tatsächlich die Argo-Synchronisierung und den Ingress-Healthcheck bestätigt.
