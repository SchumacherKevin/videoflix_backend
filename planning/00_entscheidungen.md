# Decision Log

Stand: 01.12.2026 – Planungs-Interviews (Runde 1: D01–D11, Runde 2: D12–D23) und Entscheidungen aus der Umsetzung (D24–D34).

| # | Thema | Entscheidung | Begründung |
| :-- | :--- | :--- | :--- |
| D01 | Ort der Planung | `videoflix_backend/planning/`, wird committet | Zeigt die Arbeitsweise (bleibt auch bei Abgabe, siehe D14) |
| D02 | User-Model | Custom User auf Basis von `AbstractUser`, `email` unique, `username` intern = E-Mail | Entrypoint ruft `create_superuser(username=…)` auf → `username` muss bleiben |
| D03 | Video-Eingang | Upload im Django-Admin → Signal → RQ-Job erzeugt HLS (480p/720p/1080p) **und** Thumbnail per FFmpeg | Kein manueller Schritt, Checkliste: „Ein Bild aus dem Video reicht“ |
| D04 | Tests | pytest + pytest-django + pytest-cov, Ziel ≥ 80 % Coverage, Tests im selben/nächsten Schritt wie das Feature | Sicherheit bei Refactoring (14-Zeilen-Regel) |
| D05 | Kategorien | Eigenes Model `Category`, FK von `Video`; API liefert den Namen als String | Im Admin pflegbar, Frontend gruppiert per String |
| D06 | E-Mail | Echtes SMTP über `.env`, Versand asynchron per Django RQ, HTML + Plaintext | Checkliste fordert Versand; RQ hält den Request schnell |
| D07 | Git | Conventional Commits (`feat`, `fix`, `test`, `docs`, `chore`, `refactor`, `style`), englisch, direkt auf `main` | Einzelprojekt, regelmäßige kleine Commits |
| D08 | Sprache | Code, Docstrings, README englisch – Planung deutsch | — |
| D09 | App-Struktur | `auth_app` + `video_app`, jeweils mit `api/` (`serializers.py`, `views.py`, `urls.py`, `permissions.py`) + `utils.py` | DA-Konvention, Checkliste: Helfer in `utils.py`/`functions.py` |
| D10 | Aufräumen | `post_delete` löscht Original, HLS-Ordner, Thumbnail; Ersetzen der Datei → alte Dateien löschen + neu konvertieren | Keine verwaisten Dateien im Media-Volume |
| D11 | Video-Status | Feld `status`: `pending` / `processing` / `ready` / `failed`; `/api/video/` liefert nur `ready` | Player bekommt nie ein halbfertiges Video |
| D12 | Logo in E-Mails | `Logo.svg` einmalig in PNG umwandeln, als **Inline-Anhang (CID)** einbetten (`<img src="cid:logo">`) | SVG wird von Gmail & Co. nicht angezeigt, localhost ist für Mailclients unerreichbar |
| D13 | Media-Auslieferung | `/media/` über Django-`serve()`-Route, **unabhängig von DEBUG** | Thumbnails funktionieren auch mit `DEBUG=False` |
| D14 | Planungsordner | Bleibt im Repo, auch bei Abgabe | Gehört zum Backend-Projekt |
| D15 | JWT-Laufzeiten | Access **30 min**, Refresh **1 Tag**, **keine** Rotation | Frontend refresht alle 20 min; Doku liefert beim Refresh nur `access` |
| D16 | Passwort-Reset-Request | **Immer 200** mit gleichem Text, Mail nur an existierende **aktive** User | Checkliste: keine Auskunft über Kontoexistenz |
| D17 | Registrierung mit inaktiver E-Mail | Allgemeiner Fehler **400**, keine neue Mail | Gleiches Verhalten wie jedes Duplikat |
| D18 | Login-Fehler | **400** `{"detail": "Please check your input and try again."}` – auch bei inaktivem User | Allgemeine Meldung laut Checkliste |
| D19 | Passwort-Regeln | **Nur Mindestlänge 8** (`MinimumLengthValidator`, `min_length=8`), andere Validatoren aus `AUTH_PASSWORD_VALIDATORS` entfernen | Identisch zur Frontend-Prüfung |
| D20 | Testvideos | Lizenzfreie Kurzclips (Pexels/Pixabay), < 1 min | Schnelle Konvertierung beim Entwickeln |
| D21 | SMTP in Dev | **Mailtrap Sandbox** (`sandbox.smtp.mailtrap.io`, Port 2525 oder 587, TLS) | Mails abfangen und Design prüfen; Zugangsdaten nur in `.env` |
| D22 | Link-Gültigkeit | Aktivierung **3 Tage**, Passwort-Reset **1 Stunde** (`PASSWORD_RESET_TIMEOUT = 3600`; Aktivierungs-Generator mit eigenem Timeout) | Reset ist sicherheitskritischer |
| D23 | Rate Limits | **Keine** Drosselung | Laut Doku „No limit“ |

## Entscheidungen aus der Umsetzung
| # | Thema | Entscheidung | Begründung |
| :-- | :--- | :--- | :--- |
| D24 | Static-Files | `STORAGES['staticfiles']` mit WhiteNoise statt `STATICFILES_STORAGE` | `STATICFILES_STORAGE` wird ab Django 5.1 ignoriert |
| D25 | Thumbnail-Route | `document_root` zeigt direkt auf `media/videos/thumbnails/` | Mit `MEDIA_ROOT` als Root war per `../` jede Media-Datei erreichbar |
| D26 | Aktivierungs-Token | Eigenes `check_token` (aufgeteilt in kleine Methoden) mit `ACTIVATION_TOKEN_TIMEOUT` | Django 5.2 liest in `check_token` fest `PASSWORD_RESET_TIMEOUT` |
| D27 | Reset-Mail-Text | „valid for 1 hour“ statt „24 hours“ aus der Designvorlage | Text muss zur tatsächlichen Gültigkeit (D22) passen |
| D28 | HLS-Segmente | Keyframes alle 6 s erzwungen (`-force_key_frames`) | Ohne: x264-Keyframes nur ~alle 10 s → Segmente länger als `-hls_time` |
| D29 | Thumbnail | Bild bei Sekunde 1, Fallback auf das erste Bild | Bei Videos < 1 s liefert FFmpeg Exit-Code 0, aber keine Datei |
| D30 | Status-/Thumbnail-Updates | Per `update()` ohne Signals, mit expliziter Cache-Invalidierung (`update_video`) | Kein erneutes Auslösen der Verarbeitung durch `post_save` |
| D31 | Cache-Key | `video_list:<version>:<host>`, Invalidierung über Versionszähler (Zeitstempel) | `thumbnail_url` ist absolut; `delete_pattern` gibt es nur bei django-redis |
| D32 | RQ-Timeout | `PROCESSING_TIMEOUT = 3600` s pro Verarbeitungs-Job | RQ-Default 900 s reicht für längere Videos in drei Auflösungen nicht |
| D33 | Tests | autouse-Fixtures: `LocMemCache`, `StaticFilesStorage`, temporäres `MEDIA_ROOT`, RQ-`enqueue` gemockt | Tests laufen ohne Redis und ohne `collectstatic`, keine Dateien im Projekt |
| D34 | requirements.txt | Ohne Backports für Python < 3.11 (`async-timeout`, `exceptiongroup`, `tomli`) | Docker nutzt Python 3.12; pip zieht sie bei Bedarf automatisch nach |

## Aus dem Frontend abgeleitete (nicht verhandelbare) Punkte
| # | Punkt | Konsequenz |
| :-- | :--- | :--- |
| F01 | API-Basis `http://127.0.0.1:8000/api/` | Frontend muss unter `127.0.0.1:5500` geöffnet werden (gleiche Site → Cookies mit `SameSite=Lax` funktionieren) |
| F02 | Requests mit `credentials: 'include'`, kein CSRF-Header | `django-cors-headers` mit `CORS_ALLOW_CREDENTIALS = True`; Cookie-JWT-Auth ohne CSRF-Enforcement |
| F03 | Aktivierungslink: `<FRONTEND_URL>/pages/auth/activate.html?uid=<uidb64>&token=<token>` | neue Env-Variable `FRONTEND_URL` |
| F04 | Reset-Link: `<FRONTEND_URL>/pages/auth/confirm_password.html?uid=<uidb64>&token=<token>` | dito |
| F05 | Frontend refresht den Token alle **20 min** | `ACCESS_TOKEN_LIFETIME` > 20 min (Vorschlag 30 min) |
| F06 | Hls.js lädt Segmente relativ zur Playlist, d. h. `…/480p/000.ts` **ohne** Slash | Segment-Route muss mit **und** ohne Trailing Slash matchen |
| F07 | Fehler werden per `extractErrorMessages` aus beliebig verschachteltem JSON gelesen | Fehler-Responses als `{"detail": "…"}` oder Serializer-Errors, Texte allgemein halten |
| F08 | Login-Seite bekommt bei Fehler nur einen Toast | Allgemeine Meldung: „Please check your input and try again.“ |
| F09 | Kategorie „newest“ wird im Frontend aus `created_at` (< 5 Tage) berechnet | Backend muss nichts dafür tun |
| F10 | Docker-Entrypoint benötigt LF-Zeilenenden (Windows-Rechner!) | `.gitattributes`: `*.sh text eol=lf` |
