# Roadmap – 1 Schritt = 1 Commit

Legende: `[ ]` offen · `[x]` erledigt · *(kein Commit)* = reiner Prüf-/Lokalschritt
Jeder Schritt: umsetzen → kurz prüfen → `git add` → `git commit -m "<Message>"`.

---

## M0 – Repository-Grundlage
- [x] **0.1** `.gitignore` (`.env`, `venv/`, `__pycache__/`, `media/`, `static/`, `.coverage`, `htmlcov/`, `.pytest_cache/`) und `.gitattributes` (`*.sh text eol=lf`)
  → `chore: add gitignore and gitattributes`
- [x] **0.2** Docker-Dateien aus `docs/` unverändert ins Backend-Root kopieren (`backend.Dockerfile`, `backend.entrypoint.sh`, `docker-compose.yml`, `.dockerignore`, `.env.template`)
  → `chore: add docker setup from course template`
- [x] **0.3** Planungsordner committen
  → `docs: add project planning`
- [x] **0.4** venv anlegen, DA-Pakete installieren, `requirements.txt` erzeugen
  → `chore: add base requirements`
- [x] **0.5** `django-admin startproject core .`
  → `feat: create django project core`
- [x] **0.6** `settings.py` exakt nach DA-README anpassen (dotenv, SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, django_rq, whitenoise, DB, CACHES, RQ_QUEUES, static/media)
  → `chore: configure settings per course template`
- [ ] **0.7** `.env` lokal aus `.env.template` erstellen und befüllen, Mailtrap-Sandbox-Zugang anlegen *(kein Commit – .env ist ignoriert)*

## M1 – Custom User (vor dem ersten `migrate`!)
- [x] **1.1** App `auth_app` anlegen, in `INSTALLED_APPS` eintragen, `api/`-Paket mit leeren Modulen
  → `feat(auth): add auth_app skeleton`
- [x] **1.2** `CustomUser(AbstractUser)` mit `email` unique, `AUTH_USER_MODEL`, Migration erzeugen
  → `feat(auth): add custom user model`
- [x] **1.3** User im Admin registrieren (`UserAdmin`-Basis)
  → `feat(auth): register custom user in admin`
- [ ] **1.4** Erster Start `docker compose up --build`, Admin-Login testen *(kein Commit, ggf. Fix-Commit)*

## M2 – Basis-Konfiguration
- [x] **2.1** DRF, SimpleJWT, cors-headers installieren, `requirements.txt` aktualisieren, Apps eintragen
  → `chore: add drf, simplejwt and cors-headers`
- [x] **2.2** CORS (`CORS_ALLOWED_ORIGINS` aus Env, Credentials) + Middleware
  → `chore: configure cors for frontend`
- [x] **2.3** `SIMPLE_JWT`-Settings (30 min / 1 Tag / keine Rotation), Blacklist-App, Cookie-Settings (`AUTH_COOKIE_SECURE`)
  → `chore: configure simplejwt and auth cookies`
- [x] **2.3b** Passwort-Validatoren auf Mindestlänge 8 reduzieren, `PASSWORD_RESET_TIMEOUT = 3600`, `ACTIVATION_TOKEN_TIMEOUT`
  → `chore: configure password rules and token timeouts`
- [x] **2.4** E-Mail-Settings aus Env, `FRONTEND_URL`; `.env.template` um neue Variablen ergänzen
  → `chore: configure email and frontend url settings`
- [x] **2.5** `core/urls.py`: `api/`-Include für `auth_app`
  → `chore: wire api urls`
- [x] **2.5b** Media-Route über `serve()` unabhängig von DEBUG (nur Thumbnails freigeben)
  → `feat: serve thumbnails independent of debug mode`
- [x] **2.6** pytest einrichten (`pytest.ini`, `conftest.py` mit `api_client`- und `user`-Fixtures), Smoke-Test
  → `test: set up pytest with django`
- [ ] **2.7** flake8-Konfiguration (`setup.cfg`, max-line-length, Excludes)
  → `chore: add flake8 config`

## M3 – Registrierung & Aktivierung (US1)
- [ ] **3.1** `tokens.py`: `AccountActivationTokenGenerator` mit `is_active` im Hash und eigenem 3-Tage-Timeout (+ Tests inkl. Ablauf)
  → `feat(auth): add one-time activation token generator`
- [ ] **3.2** `utils.py`: `encode_uid`, `decode_uid_to_user`, `build_frontend_link` (+ Tests)
  → `feat(auth): add uid and frontend link helpers`
- [ ] **3.3** `RegistrationSerializer` (Duplikat, Passwortgleichheit, Validatoren, allgemeine Fehler)
  → `feat(auth): add registration serializer`
- [ ] **3.4** Tests Serializer
  → `test(auth): cover registration serializer`
- [ ] **3.5a** `Logo.svg` → `auth_app/assets/logo.png` konvertieren, Helfer `attach_inline_logo(message)` in `emails.py`
  → `feat(auth): add inline logo for emails`
- [ ] **3.5** E-Mail-Templates `activation.html`/`.txt` nach Designvorlage (inline CSS, responsive)
  → `feat(auth): add activation email templates`
- [ ] **3.6** `emails.py`: `send_activation_email(user_id, uidb64, token)` (render + `EmailMultiAlternatives`)
  → `feat(auth): add activation email sender`
- [ ] **3.7** `RegisterView` + URL, Enqueue per RQ nach Commit, 201-Response
  → `feat(auth): add register endpoint`
- [ ] **3.8** Tests Register-View (Enqueue gemockt) + Mail-Rendering
  → `test(auth): cover register endpoint and activation email`
- [ ] **3.9** `ActivateView` + URL (200/400)
  → `feat(auth): add account activation endpoint`
- [ ] **3.10** Tests Aktivierung (gültig, ungültig, zweimal benutzt)
  → `test(auth): cover account activation`
- [ ] **3.11** Manuell: Registrierung im Frontend, Mail in Mailtrap prüfen (Design, Logo, mobil), Link aktiviert *(kein Commit)*

## M4 – Login, Refresh, Logout (US2, US3)
- [ ] **4.1** `authentication.py`: `CookieJWTAuthentication`, in `REST_FRAMEWORK` als Default
  → `feat(auth): authenticate requests via access token cookie`
- [ ] **4.2** `utils.py`: `set_auth_cookies`, `set_access_cookie`, `delete_auth_cookies` (+ Tests)
  → `feat(auth): add auth cookie helpers`
- [ ] **4.3** `LoginSerializer` (E-Mail/Passwort, inaktiv → allgemeiner Fehler)
  → `feat(auth): add login serializer`
- [ ] **4.4** `LoginView` + URL (Cookies setzen, Response laut Doku)
  → `feat(auth): add login endpoint`
- [ ] **4.5** Tests Login (ok, falsches Passwort, inaktiv, unbekannt, Cookies HttpOnly)
  → `test(auth): cover login endpoint`
- [ ] **4.6** `CookieTokenRefreshView` + URL (400/401/200)
  → `feat(auth): add cookie based token refresh endpoint`
- [ ] **4.7** Tests Refresh
  → `test(auth): cover token refresh`
- [ ] **4.8** `LogoutView` + URL (Blacklist, Cookies löschen, 400 ohne Cookie)
  → `feat(auth): add logout endpoint with token blacklist`
- [ ] **4.9** Tests Logout (inkl. Refresh danach → 401)
  → `test(auth): cover logout`

## M5 – Passwort zurücksetzen (US4)
- [ ] **5.1** Templates `password_reset.html`/`.txt` nach Designvorlage
  → `feat(auth): add password reset email templates`
- [ ] **5.2** `send_password_reset_email` in `emails.py`
  → `feat(auth): add password reset email sender`
- [ ] **5.3** `PasswordResetSerializer` + `PasswordResetView` + URL (immer 200)
  → `feat(auth): add password reset request endpoint`
- [ ] **5.4** Tests Reset-Request (aktiv / inaktiv / unbekannt → gleiche Response, Mail nur bei aktiv)
  → `test(auth): cover password reset request`
- [ ] **5.5** `PasswordConfirmSerializer` + `PasswordConfirmView` + URL
  → `feat(auth): add password reset confirm endpoint`
- [ ] **5.6** Tests Confirm (ok, Mismatch, < 8 Zeichen, ungültiger Token, Token nach 1 h abgelaufen, Token nach Nutzung ungültig, Login mit neuem Passwort)
  → `test(auth): cover password reset confirm`

## M6 – Video-Models
- [ ] **6.1** App `video_app` anlegen, eintragen, `api/`-Paket, URL-Include
  → `feat(video): add video_app skeleton`
- [ ] **6.2** `Category`-Model + Admin + Migration
  → `feat(video): add category model`
- [ ] **6.3** Pillow installieren, `Video`-Model (Status-Choices, Ordering) + Migration
  → `feat(video): add video model with processing status`
- [ ] **6.4** Video-Admin (list_display inkl. Status, Filter, readonly thumbnail/status)
  → `feat(video): register video in admin`
- [ ] **6.5** Model-Tests
  → `test(video): cover category and video models`

## M7 – HLS-Pipeline (Django RQ + FFmpeg)
- [ ] **7.1** `utils.py`: Konstanten (`RESOLUTIONS`), Pfad-Helfer `get_hls_dir`, `get_playlist_path`, `get_segment_path` (+ Tests)
  → `feat(video): add hls path helpers`
- [ ] **7.2** `utils.py`: `build_hls_command`, `build_thumbnail_command` (+ Tests)
  → `feat(video): add ffmpeg command builders`
- [ ] **7.3** `tasks.py`: `generate_thumbnail(video_id)`
  → `feat(video): add thumbnail generation task`
- [ ] **7.4** `tasks.py`: `convert_to_hls(video_id, resolution)`
  → `feat(video): add hls conversion task`
- [ ] **7.5** `tasks.py`: `process_video(video_id)` mit Statuswechseln + Fehlerbehandlung/Logging
  → `feat(video): orchestrate video processing with status`
- [ ] **7.6** Tests Tasks (`subprocess.run` gemockt)
  → `test(video): cover processing tasks`
- [ ] **7.7** `signals.py` + `apps.ready()`: Enqueue bei Neuanlage (`on_commit`, `job_timeout`)
  → `feat(video): enqueue processing after upload`
- [ ] **7.8** `utils.py`: `delete_video_files` + `post_delete`-Signal
  → `feat(video): clean up files on video delete`
- [ ] **7.9** `pre_save`: Datei ersetzt → alte Dateien löschen, neu verarbeiten
  → `feat(video): reprocess video when file is replaced`
- [ ] **7.10** Tests Signals
  → `test(video): cover video signals`
- [ ] **7.11** Manuell: lizenzfreien Kurzclip (Pexels/Pixabay, < 1 min) im Admin hochladen, RQ-Log + Media-Volume prüfen *(kein Commit)*

## M8 – Video-API (US5, US6)
- [ ] **8.1** `VideoListSerializer` (`thumbnail_url` absolut, `category` als Name)
  → `feat(video): add video list serializer`
- [ ] **8.2** `VideoListView` + URL (nur `ready`, `-created_at`, `select_related`)
  → `feat(video): add video list endpoint`
- [ ] **8.3** Tests Liste (401 ohne Cookie, Filter, Reihenfolge, Felder)
  → `test(video): cover video list endpoint`
- [ ] **8.4** `HlsPlaylistView` + URL (Validierung, Content-Type, 404)
  → `feat(video): add hls playlist endpoint`
- [ ] **8.5** `HlsSegmentView` + URLs mit/ohne Slash
  → `feat(video): add hls segment endpoint`
- [ ] **8.6** Tests Streaming (ok, falsche Auflösung, ungültiges Segment, Path Traversal, nicht `ready`, 401)
  → `test(video): cover hls streaming endpoints`

## M9 – Caching (Redis)
- [ ] **9.1** Video-Liste cachen (`utils.get_cached_video_list` / Cache-Key-Konstante)
  → `feat(video): cache video list in redis`
- [ ] **9.2** Invalidierung in Signals und nach Statuswechsel im Task
  → `feat(video): invalidate video list cache on changes`
- [ ] **9.3** Tests Caching (LocMemCache)
  → `test(video): cover video list caching`

## M10 – End-to-End mit Frontend
- [ ] **10.1** Alle User Stories im Frontend durchklicken (Checkliste in `01_anforderungen.md`) *(kein Commit)*
- [ ] **10.2** Gefundene Fehler: je Fehler ein Commit
  → `fix(<scope>): …`

## M11 – Qualität & Abgabe
- [ ] **11.1** Alle Funktionen ≤ 14 Zeilen prüfen, ggf. aufteilen
  → `refactor: split functions exceeding 14 lines`
- [ ] **11.2** flake8 sauber, ungenutzte Imports/Variablen entfernen
  → `style: fix pep8 findings`
- [ ] **11.3** Docstrings für alle Module, Klassen, Funktionen
  → `docs: add docstrings`
- [ ] **11.4** Coverage-Report prüfen (≥ 80 %), Lücken schließen
  → `test: increase coverage`
- [ ] **11.5** `README.md` (Features, Tech-Stack, Setup mit Docker, Env-Variablen, Endpoints, Tests, Video-Upload)
  → `docs: add project readme`
- [ ] **11.6** `requirements.txt` final prüfen (`pip list --not-required`)
  → `chore: update requirements`
- [ ] **11.7** Frischer Klon in leeren Ordner → `.env` aus Template → `docker compose up --build` → alles läuft *(kein Commit)*
- [ ] **11.8** Planungsdateien final aktualisieren (alle Checkboxen, Entscheidungen) – Ordner bleibt im Repo (D14)
  → `docs: finalize planning`
