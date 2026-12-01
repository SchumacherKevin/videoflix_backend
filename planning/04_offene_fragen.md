# Offene Fragen

Alle Fragen aus Runde 1 und 2 sind entschieden → siehe [00_entscheidungen.md](00_entscheidungen.md).

| # | Frage | Entscheidung |
| :-- | :--- | :--- |
| Q01 | Logo in E-Mails | D12 – PNG als CID-Inline-Anhang |
| Q02 | Media bei DEBUG=False | D13 – `serve()`-Route unabhängig von DEBUG |
| Q03 | Planungsordner bei Abgabe | D14 – bleibt im Repo |
| Q04 | Token-Laufzeiten | D15 – 30 min / 1 Tag, keine Rotation |
| Q05 | Reset bei unbekannter E-Mail | D16 – immer 200, Mail nur an aktive User |
| Q06 | Registrierung mit inaktiver E-Mail | D17 – 400 allgemein |
| Q07 | Status-Code Login-Fehler | D18 – 400 allgemein |
| Q08 | Passwort-Regeln | D19 – nur Mindestlänge 8 |
| Q09 | Testvideos | D20 – lizenzfreie Kurzclips |
| Q10 | SMTP in Dev | D21 – Mailtrap Sandbox |
| Q11 | Link-Gültigkeit | D22 – Aktivierung 3 Tage, Reset 1 Stunde |
| Q12 | Rate Limits | D23 – keine |

## Neue offene Fragen
Keine offenen Fragen zur Umsetzung – Entscheidungen aus der Umsetzung stehen als D24–D34 in `00_entscheidungen.md`.

### Offene manuelle Abnahmeschritte (Docker)
| Schritt | Inhalt |
| :-- | :-- |
| 0.7 / 1.4 | `.env` befüllen, erster `docker compose up --build`, Admin-Login |
| 3.11 | Registrierung im Frontend, Mail in Mailtrap prüfen, Aktivierungslink |
| 7.11 | Kurzclip im Admin hochladen, Status bis `ready`, HLS-Ordner prüfen |
| 10.1 | Alle User Stories im Frontend durchklicken |
| 11.7 | Frischer Klon → `.env` → `docker compose up --build` → `docker compose exec web pytest --cov` |
