# Start (applauncher)

Eine Start-App für deine HTML-Projekte aus GitHub, auf Handy und Rechner. Eine Datei, ohne Abhängigkeiten.

- **Projekte starten:** Start findet die HTML-Dateien in deinen Repos (auch privaten) und lädt beim Öffnen immer die neueste Fassung. Ohne Netz startet die zuletzt geladene.
- **Kommentieren wie bei Artifacts:** „Kommentieren“ antippen, dann die Stelle auf der Seite. Der Kommentar wird ein GitHub-Issue im Repo des Projekts, mit Bereich, Element und Text an der Stelle. Claude liest und beantwortet diese Issues. Offene Kommentare erscheinen als Punkte an ihrer Stelle, Antworten und „Erledigt“ gehen direkt dort.
- **Als Artifact öffnen:** Projekte mit fester Artifact-Adresse auf claude.ai (bisher Life OS) haben auf der Kachel und in der Leiste einen zweiten Knopf. Dort laufen Claude-Funktionen ohne eigenen Schlüssel, etwa der Sprachen-Coach. Adressen stehen in `ARTIFACTS` in `index.html`.
- **Version:** einen anderen Branch öffnen, etwa um einen Pull Request vor dem Merge am Handy auszuprobieren.
- **Installierbar:** über https als App auf dem Startbildschirm (Teilen > Zum Home-Bildschirm).

## Einrichten

1. Diese Dateien in ein **öffentliches** Repo legen und GitHub Pages einschalten (Settings > Pages > Branch `main`). Im Code steht nichts Geheimes.
2. Einen [fein abgestuften Zugangsschlüssel](https://github.com/settings/personal-access-tokens/new) anlegen: nur die eigenen Repos, Rechte „Contents: Read“ und „Issues: Read and write“.
3. Die Pages-Adresse auf Handy und Rechner öffnen und den Schlüssel einmal eingeben. Er bleibt nur auf dem jeweiligen Gerät.

## Daten

Die Projekte laufen in einem Rahmen auf der Adresse von Start und speichern dort im Browser (localStorage), also pro Gerät.
Umzug und Sicherung über die Projekte selbst (Life OS: Ziele > Daten sichern).

## Entwicklung

Aufbau, Speicher und Kommentar-Anker stehen im Kopfkommentar des Skripts in `index.html`.
Rauchtest: `python3 tests/smoke.py` (Playwright, GitHub nachgebildet, Rechner- und Handybreite).
