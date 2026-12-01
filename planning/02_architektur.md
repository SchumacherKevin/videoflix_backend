# Architektur

## 1. Projektstruktur (Ziel)
```
videoflix_backend/
├── .env.template            # aus docs/, um FRONTEND_URL u. a. ergänzt
├── .gitignore / .gitattributes
├── backend.Dockerfile       # unverändert aus docs/
├── backend.entrypoint.sh    # unverändert aus docs/ (LF!)
├── docker-compose.yml       # unverändert aus docs/
├── .dockerignore            # unverändert aus docs/
├── requirements.txt
├── pytest.ini / setup.cfg   # pytest + flake8
├── manage.py
├── README.md
├── planning/
├── core/                    # settings.py, urls.py, wsgi.py
├── auth_app/
│   ├── models.py            # CustomUser
│   ├── admin.py
│   ├── tokens.py            # AccountActivationTokenGenerator
│   ├── authentication.py    # CookieJWTAuthentication
│   ├── utils.py             # Cookie-Helfer, uid/token-Helfer, Link-Builder
│   ├── emails.py            # Mail bauen + senden (RQ-Jobs)
│   ├── templates/auth_app/emails/{activation,password_reset}.{html,txt}
│   ├── assets/logo.png      # aus Logo.svg konvertiert, als CID-Inline-Anhang (D12)
│   ├── api/{serializers,views,urls}.py
│   └── tests/
└── video_app/
    ├── models.py            # Category, Video
    ├── admin.py
    ├── signals.py           # post_save / pre_save / post_delete
    ├── tasks.py             # RQ-Jobs: Thumbnail, HLS, Orchestrierung
    ├── utils.py             # FFmpeg-Kommandos, Pfade, Datei-Aufräumen, Cache-Keys
    ├── api/{serializers,views,urls,permissions}.py
    └── tests/
```

## 2. Pakete (`requirements.txt`)
Vorgabe DA: `Django`, `djangorestframework`, `django-rq`, `django-redis`, `gunicorn`, `psycopg2-binary`, `python-dotenv`, `whitenoise`
Zusätzlich: `djangorestframework-simplejwt` (inkl. `token_blacklist`), `django-cors-headers`, `Pillow` (ImageField), `pytest`, `pytest-django`, `pytest-cov`, `flake8`

## 3. Models
### `auth_app.CustomUser(AbstractUser)`
- `email = EmailField(unique=True)`
- `username` bleibt (Entrypoint-Kompatibilität), wird bei Registrierung = `email` gesetzt
- `is_active = False` bei Registrierung
- `AUTH_USER_MODEL = "auth_app.CustomUser"` – **vor der ersten Migration** setzen

### `video_app.Category`
- `name = CharField(max_length=50, unique=True)`; `__str__` → name; Ordering `name`

### `video_app.Video`
| Feld | Typ |
| :-- | :-- |
| `title` | CharField(120) |
| `description` | TextField |
| `category` | FK → Category, `on_delete=PROTECT`, `related_name="videos"` |
| `video_file` | FileField(`upload_to="videos/originals/"`) |
| `thumbnail` | ImageField(`upload_to="videos/thumbnails/"`, blank=True) – von FFmpeg befüllt |
| `status` | CharField, choices `pending/processing/ready/failed`, default `pending` |
| `created_at` | DateTimeField(auto_now_add) |
- `Meta.ordering = ["-created_at"]`

### Media-Layout
```
media/videos/originals/<datei>.mp4
media/videos/thumbnails/<id>.jpg
media/videos/hls/<id>/<480p|720p|1080p>/index.m3u8
media/videos/hls/<id>/<res>/000.ts, 001.ts, …
```

## 4. Abläufe

### Registrierung & Aktivierung
1. `POST /api/register/` → Serializer validiert (E-Mail-Format, Duplikat – auch inaktive Konten, Passwörter gleich, Mindestlänge 8) → Fehler immer allgemein (400).
2. User wird inaktiv angelegt → `uidb64 = urlsafe_base64_encode(force_bytes(pk))`, `token = activation_token.make_token(user)`.
3. `django_rq.enqueue(send_activation_email, user.pk, uidb64, token)` – nach `transaction.on_commit`.
4. Response 201 mit `user` und `token`.
5. `GET /api/activate/<uidb64>/<token>/` → User finden, Token prüfen, `is_active = True` → 200, sonst 400.
- `AccountActivationTokenGenerator(PasswordResetTokenGenerator)` mischt `is_active` in den Hash → Link ist nur einmal gültig.
- Gültigkeit: Aktivierung 3 Tage, Reset 1 Stunde. `PASSWORD_RESET_TIMEOUT = 3600` gilt für den Standard-Generator; der Aktivierungs-Generator bekommt ein eigenes Timeout (`ACTIVATION_TOKEN_TIMEOUT = 259200`). Befund (Django 5.2): `check_token` liest fest `settings.PASSWORD_RESET_TIMEOUT` → `AccountActivationTokenGenerator` überschreibt `check_token` (aufgeteilt in `_parse_timestamp`, `_has_valid_signature`, `_is_expired`) und prüft gegen `ACTIVATION_TOKEN_TIMEOUT`.

### Login / Cookies / Refresh / Logout
- `CookieJWTAuthentication(JWTAuthentication)`: liest `request.COOKIES["access_token"]`, validiert über SimpleJWT. Als einzige `DEFAULT_AUTHENTICATION_CLASSES` (keine SessionAuth → kein CSRF-Zwang).
- Login: `authenticate(username=email, password=…)`; `None` oder inaktiv → 400 `{"detail": "Please check your input and try again."}`. Bei Erfolg `RefreshToken.for_user(user)` und `set_auth_cookies(response, access, refresh)`.
- Cookie-Optionen über Settings: `httponly=True`, `secure=AUTH_COOKIE_SECURE` (Env, Dev `False`), `samesite="Lax"`, `max_age` = Token-Lifetime.
- Refresh: Cookie fehlt → 400, ungültig/geblacklistet → 401, sonst neuen Access-Cookie setzen (keine Rotation, D15).
- Logout: Cookie fehlt → 400, sonst `RefreshToken(token).blacklist()` (Fehler ignorieren), beide Cookies löschen → 200. Permission `AllowAny` (Access kann abgelaufen sein).

### Passwort zurücksetzen
1. `POST /api/password_reset/` → existiert aktiver User mit E-Mail? Dann Mail per RQ (`default_token_generator`). **Immer** 200.
2. `POST /api/password_confirm/<uidb64>/<token>/` → Token prüfen (max. 1 Stunde alt), Passwörter gleich + Mindestlänge 8 → `set_password` → 200; sonst 400. Token wird durch Passwortwechsel automatisch ungültig.

### Video-Pipeline
1. Admin speichert Video → `post_save` (created) → `transaction.on_commit(lambda: enqueue(process_video, pk))`.
2. `pre_save` erkennt geänderte `video_file` → alte Dateien löschen, Status `pending`, nach dem Speichern neu einreihen.
3. `process_video(pk)`: Status `processing` → `generate_thumbnail` → für jede Auflösung `convert_to_hls` → Status `ready`; Exception → `failed` + Log. Status-Updates per `Video.objects.filter(pk=pk).update(...)` (löst keine Signals aus).
4. `post_delete` → Original, Thumbnail und `hls/<id>/` löschen, Cache invalidieren.
- FFmpeg-Kommandos als reine Funktionen (testbar), Ausführung via `subprocess.run(cmd, check=True)`:
  - HLS: `ffmpeg -i <src> -vf scale=-2:<h> -c:v libx264 -preset veryfast -crf 23 -c:a aac -b:a 128k -hls_time 6 -hls_playlist_type vod -hls_segment_filename <dir>/%03d.ts <dir>/index.m3u8`
  - Thumbnail: `ffmpeg -ss 00:00:01 -i <src> -frames:v 1 -vf scale=640:-2 <thumb>.jpg`
- Höhen: `{"480p": 480, "720p": 720, "1080p": 1080}`; Job-Timeout großzügig (z. B. 3600 s) per `enqueue(..., job_timeout=…)`, da `DEFAULT_TIMEOUT` 900 s.

### Streaming
- Manifest/Segment-Views: `resolution in ALLOWED_RESOLUTIONS`, Segment per Regex, Video `ready` → sonst 404.
- `FileResponse(open(path, "rb"), content_type=…)`, Pfad nur aus validierten Teilen bauen (kein Path Traversal).
- URL: `path("video/<int:movie_id>/<str:resolution>/<str:segment>/")` **und** `path(".../<str:segment>")`; `index.m3u8`-Route **vor** der Segment-Route.

### Caching (Redis)
- Video-Liste (serialisierte Daten) 15 min cachen. Key: `video_list:<version>:<host>` – der Host gehört dazu, weil `thumbnail_url` absolut ist.
- Invalidierung über Versionszähler `video_list_version` (Zeitstempel in ns): neue Version = alle Hosts auf einmal ungültig. `delete_pattern` gibt es nur bei django-redis, der Zähler funktioniert mit jedem Cache-Backend.
- Invalidierung bei Video save/delete, Kategorie save/delete und Status-Änderung im Task.
- Tests: autouse-Fixture in `conftest.py` stellt auf `LocMemCache` um und leert den Cache je Test.

### Thumbnails ausliefern
- `thumbnail_url = request.build_absolute_uri(video.thumbnail.url)`.
- Media-Auslieferung über eigene Route in `core/urls.py`: `re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})` – **unabhängig von DEBUG** (D13). Thumbnails ohne Login abrufbar; HLS-Dateien werden nur über die geschützten API-Views ausgeliefert (Media-Route für `videos/hls/` und `videos/originals/` sperren bzw. nur `videos/thumbnails/` freigeben).

## 5. Settings-Ergänzungen (über DA-Vorgabe hinaus)
- `INSTALLED_APPS`: `rest_framework`, `rest_framework_simplejwt.token_blacklist`, `corsheaders`, `auth_app`, `video_app`
- `MIDDLEWARE`: `corsheaders.middleware.CorsMiddleware` möglichst weit oben
- `CORS_ALLOWED_ORIGINS` aus Env (`http://127.0.0.1:5500,http://localhost:5500`), `CORS_ALLOW_CREDENTIALS = True`
- `REST_FRAMEWORK`: Auth `CookieJWTAuthentication`, Permission `IsAuthenticated`, Renderer JSON
- `SIMPLE_JWT`: Access 30 min, Refresh 1 Tag, `ROTATE_REFRESH_TOKENS = False`
- `AUTH_PASSWORD_VALIDATORS`: nur `MinimumLengthValidator` mit `min_length: 8`
- `PASSWORD_RESET_TIMEOUT = 3600`, `ACTIVATION_TOKEN_TIMEOUT = 259200`
- Keine Throttle-Klassen (D23)
- E-Mail: `EMAIL_BACKEND` smtp, `EMAIL_HOST/PORT/USER/PASSWORD/USE_TLS/USE_SSL`, `DEFAULT_FROM_EMAIL` aus Env (Dev: Mailtrap Sandbox, D21)
- Neue Env-Variablen: `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `AUTH_COOKIE_SECURE` (Namen der DA-Variablen bleiben unverändert)

## 6. Tests ausführen
`docker compose exec web pytest --cov` (läuft gegen PostgreSQL im Container). FFmpeg (`subprocess.run`), Mailversand und `django_rq.enqueue` werden gemockt.

## 7. E-Mails
- `EmailMultiAlternatives` mit Plaintext-Body + HTML-Alternative.
- Logo: `MIMEImage(logo_bytes)` mit `Content-ID: <logo>` und `Content-Disposition: inline`, `mixed_subtype = "related"`; im HTML `<img src="cid:logo" alt="Videoflix">`.
- Layout: tabellenbasiert, Inline-CSS, max. 600 px breit, responsive (Media-Query + fluide Breiten) nach den PNG-Designvorlagen.
- Versand immer als RQ-Job (`django_rq.enqueue`), Job bekommt nur IDs/Strings (keine Model-Instanzen).
