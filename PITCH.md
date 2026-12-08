# TechStyle sicherer ausliefern

## Das Risiko

Im Tag-14-Stand waren Admin-Funktionen ohne Anmeldung erreichbar. Im Admin-Bereich standen Benutzerpasswörter im Klartext. Eine Bestellung liess sich über ihre Nummer aufrufen, ohne die Sitzung des Käufers zu prüfen. Das konnte Kundendaten offenlegen und Änderungen an Produkten oder Bestellungen erlauben.

Der neue Stand schützt den Admin-Bereich, verlangt für Änderungen ein Formular-Token und speichert neue Passwörter als Hash. Bestehende Klartextpasswörter werden nach erfolgreicher Anmeldung umgestellt. Die Bestellbestätigung prüft die Sitzung, in der die Bestellung aufgegeben wurde.

## Die Lösung

Snyk prüft die Python-Abhängigkeiten auf bekannte Lücken und den Quellcode auf unsichere Muster. High- und Critical-Findings blockieren die Image-Veröffentlichung. Der Image-Scan prüft zusätzlich die Betriebssystempakete und meldet Empfehlungen für das Basisimage. Das Team kann die Ergebnisse als SARIF im Workflow herunterladen und im GitHub Security-Tab einsehen, sobald Code Scanning verfügbar ist.

## Der Beweis

Die lokalen Tests prüfen den Zugriff auf Bestellungen aus einer zweiten Sitzung, die Admin-Anmeldung, den Schutz von Formularen und die Umstellung eines früher gespeicherten Passworts. Der rote Snyk-Lauf und ein Vergleich der Container-Findings vor und nach einem Basisimage-Wechsel stehen aus. Die oben beschriebenen Risiken stammen aus der Prüfung des bestehenden Codes.

## Der Nutzen

Ungeprüfte Änderungen erreichen das Image-Repository nicht. Entwicklerinnen und Entwickler sehen die Findings im Zusammenhang mit ihrer Änderung und können sie vor dem Release beheben. Die Prüfungen laufen bei jeder relevanten Auslieferung und ergänzen manuelle Prüfungen von Geschäftslogik und Berechtigungen.
