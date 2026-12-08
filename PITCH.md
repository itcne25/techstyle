# TechStyle sicherer ausliefern

## Das Risiko

Im Tag-14-Stand waren Admin-Funktionen ohne Anmeldung erreichbar. Im Admin-Bereich standen Benutzerpasswörter im Klartext. Eine Bestellung liess sich über ihre Nummer aufrufen, ohne die Sitzung des Käufers zu prüfen. Das konnte Kundendaten offenlegen und Änderungen an Produkten oder Bestellungen erlauben.

Der neue Stand schützt den Admin-Bereich, verlangt für Änderungen ein Formular-Token und speichert neue Passwörter als Hash. Bestehende Klartextpasswörter werden nach erfolgreicher Anmeldung umgestellt. Die Bestellbestätigung prüft die Sitzung, in der die Bestellung aufgegeben wurde.

## Die Lösung

Anwendungstests prüfen die Zugriffskontrolle und die Passwortmigration. Ein Compose-Smoke-Test prüft den Bestellvorgang und die PostgreSQL-Persistenz vor der Image-Veröffentlichung. Für die Wahl des Basisimages wurden die vom ECR-Basisscan erkannten Systempakete verglichen.

## Der Beweis

Die lokalen Tests prüfen den Zugriff auf Bestellungen aus einer zweiten Sitzung, die Admin-Anmeldung, den Schutz von Formularen und die Umstellung eines früher gespeicherten Passworts. Der ECR-Basisscan für Linux/AMD64 meldete im Debian-Image 13 High-, 7 Medium- und 1 Low-Finding. Beim Alpine-Kandidaten war die Ergebnisliste leer. Der AWS-Scan bezieht sich auf die vom ECR-Scanner erkannten Systempakete.

Der Vergleich belegt den Systempaket-Scan der untersuchten Images. Die Kursnachweise für automatisierte Abhängigkeits- und Quellcodescans sowie ein blockierendes Scan-Gate stehen offen.

## Der Nutzen

Die Zugriffskontrollen schützen Bestelldaten und Admin-Funktionen. Die automatisierten Tests zeigen früh, wenn eine Änderung diese Schutzmassnahmen oder den Bestellvorgang beeinträchtigt. Der ECR-Vergleich liefert konkrete Daten für die Wahl des Basisimages.
