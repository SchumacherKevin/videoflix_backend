# Videoflix Backend – Planung

Planungsunterlagen für das Videoflix-Backend (Django + DRF, PostgreSQL, Redis, Django RQ, FFmpeg/HLS, Docker).

| Datei | Inhalt |
| :--- | :--- |
| [00_entscheidungen.md](00_entscheidungen.md) | Alle getroffenen Entscheidungen (Decision Log) |
| [01_anforderungen.md](01_anforderungen.md) | API-Vertrag, Frontend-Vertrag, DoD-Checkliste |
| [02_architektur.md](02_architektur.md) | Projektstruktur, Models, Abläufe, Settings |
| [03_roadmap.md](03_roadmap.md) | Kleinschrittiger Umsetzungsplan, **1 Schritt = 1 Commit** |
| [04_offene_fragen.md](04_offene_fragen.md) | Noch zu klärende Punkte mit Vorschlag |

## Quellen
- `../../docs/` – Docker-Vorlage der DA (README, Dockerfile, Compose, Entrypoint, .env.template)
- `../../docs/Endpoint Dokumentation.pdf` – API-Spezifikation
- `../../docs/Videoflix Checkliste.pdf` – Definition of Done
- `../../videoflix_frontend/` – vorgegebenes Frontend (Vanilla JS), E-Mail-Designvorlagen in `EmailTemplates_Backend/`

## Arbeitsregeln
- Git in der Planungsphase: **nur lesende Befehle** (`status`, `log`, `diff`, `branch`, `remote -v`).
- Ab der Umsetzung: jeder Roadmap-Schritt endet mit einem Commit (Conventional Commits, englisch, direkt auf `main`).
- Docker-Dateien der DA werden **unverändert** übernommen.
- Fortschritt wird in `03_roadmap.md` per Checkbox abgehakt.
