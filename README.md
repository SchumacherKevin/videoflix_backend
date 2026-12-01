# Videoflix Backend

Backend of **Videoflix**, a small Netflix-like video streaming platform. It is a Django REST API
that handles user accounts with email activation, cookie-based JWT authentication and converts
uploaded videos in the background into HLS streams in 480p, 720p and 1080p.

The matching frontend (Vanilla JS) and the Docker setup are provided by the
[Developer Akademie](https://developerakademie.com/); this repository contains the backend only.

---

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Quickstart](#quickstart)
- [Environment variables](#environment-variables)
- [Using the frontend](#using-the-frontend)
- [Uploading videos](#uploading-videos)
- [API endpoints](#api-endpoints)
- [Project structure](#project-structure)
- [Running the tests](#running-the-tests)
- [Code quality](#code-quality)
- [Notes](#notes)

---

## Features

- **Registration with email activation** – new accounts stay inactive until the link in the
  activation email (HTML with embedded logo, sent via Django RQ) is opened.
- **JWT authentication in HttpOnly cookies** – login sets `access_token` and `refresh_token`
  cookies; the frontend never sees the tokens.
- **Token refresh and logout** – refresh tokens are blacklisted on logout.
- **Password reset by email** – reset links are valid for one hour; the response never reveals
  whether an account exists.
- **Background video processing** – videos uploaded in the Django admin are converted by an RQ
  worker with FFmpeg into HLS (480p, 720p, 1080p) and get a thumbnail automatically. Replacing or
  deleting a video cleans up all generated files.
- **HLS streaming endpoints** – playlists and segments are only delivered to logged-in users.
- **Redis caching** – the video list is cached and invalidated whenever videos or categories change.

## Tech stack

| Area | Technology |
| :--- | :--- |
| Language / framework | Python 3.12, Django 5.2, Django REST Framework |
| Authentication | djangorestframework-simplejwt (cookie based, token blacklist) |
| Database | PostgreSQL |
| Cache / queue | Redis, django-redis, django-rq |
| Video processing | FFmpeg (HLS, thumbnails) |
| Serving | Gunicorn, WhiteNoise |
| Tests / quality | pytest, pytest-django, pytest-cov, flake8 |
| Runtime | Docker, docker compose |

## Quickstart

**Requirements:** [Docker](https://docs.docker.com/get-docker/) with docker compose and git.

```bash
git clone https://github.com/SchumacherKevin/videoflix_backend.git
cd videoflix_backend
cp .env.template .env        # then fill in the values, see below
docker compose up --build
```

The entrypoint waits for PostgreSQL, runs the migrations, creates the superuser from the
`DJANGO_SUPERUSER_*` variables, starts the RQ worker and Gunicorn.

- API: <http://127.0.0.1:8000/api/>
- Admin: <http://127.0.0.1:8000/admin/>

> [!NOTE]
> On Windows, `backend.entrypoint.sh` must keep LF line endings. The included `.gitattributes`
> takes care of this when the repository is cloned with git.

## Environment variables

All variables live in `.env` (copy of `.env.template`).

| Name | Description | Example / default |
| :--- | :--- | :--- |
| `DJANGO_SUPERUSER_USERNAME` | Username of the admin account created on start | `admin` |
| `DJANGO_SUPERUSER_PASSWORD` | Password of the admin account | `adminpassword` |
| `DJANGO_SUPERUSER_EMAIL` | Email of the admin account | `admin@example.com` |
| `SECRET_KEY` | Django secret key | long random string |
| `DEBUG` | Debug mode | `True` |
| `ALLOWED_HOSTS` | Comma separated host names | `localhost,127.0.0.1` |
| `CSRF_TRUSTED_ORIGINS` | Comma separated trusted origins | `http://localhost:5500,http://127.0.0.1:5500` |
| `CORS_ALLOWED_ORIGINS` | Origins allowed to call the API with cookies | `http://127.0.0.1:5500,http://localhost:5500` |
| `AUTH_COOKIE_SECURE` | Send JWT cookies only via HTTPS (`True` in production) | `False` |
| `FRONTEND_URL` | Base URL used for links in emails | `http://127.0.0.1:5500` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | PostgreSQL credentials | – |
| `DB_HOST` / `DB_PORT` | PostgreSQL host and port | `db` / `5432` |
| `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` | Redis connection for the RQ queue | `redis` / `6379` / `0` |
| `REDIS_LOCATION` | Redis URL for the cache | `redis://redis:6379/1` |
| `EMAIL_HOST` / `EMAIL_PORT` | SMTP server | e.g. `sandbox.smtp.mailtrap.io` / `2525` |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP credentials | – |
| `EMAIL_USE_TLS` / `EMAIL_USE_SSL` | Transport security | `True` / `False` |
| `DEFAULT_FROM_EMAIL` | Sender address – must be a valid email address | `noreply@videoflix.local` |

For development a sandbox inbox such as [Mailtrap](https://mailtrap.io/) is recommended.

## Using the frontend

1. Start the backend with `docker compose up --build`.
2. Open the frontend project in VS Code and start `index.html` with **Live Server**.
3. Open it via **<http://127.0.0.1:5500>** – not `localhost`. The frontend calls the API on
   `127.0.0.1:8000`, and the `SameSite=Lax` auth cookies are only sent within the same site.

## Uploading videos

1. Log in to the admin with the superuser.
2. Create at least one **Category** (e.g. *Drama*); videos are grouped by it on the dashboard.
3. Add a **Video** with title, description, category and the video file.
4. The upload queues a background job. The status changes from `pending` to `processing` and
   finally to `ready` (or `failed`, details in the container log of the RQ worker).
5. Only `ready` videos appear in the API. Generated files are stored in the `videoflix_media`
   volume:

```text
media/videos/originals/<file>
media/videos/thumbnails/<id>.jpg
media/videos/hls/<id>/<480p|720p|1080p>/index.m3u8 + 000.ts, 001.ts, ...
```

## API endpoints

All endpoints are prefixed with `/api/`. "Cookie" means a valid `access_token` cookie is required.

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| POST | `register/` | – | Create an inactive user and send the activation email |
| GET | `activate/<uidb64>/<token>/` | – | Activate the account (one-time link, valid 3 days) |
| POST | `login/` | – | Log in, sets `access_token` and `refresh_token` cookies |
| POST | `logout/` | refresh cookie | Blacklist the refresh token and delete both cookies |
| POST | `token/refresh/` | refresh cookie | Issue a new `access_token` cookie |
| POST | `password_reset/` | – | Send a reset email (always answers with 200) |
| POST | `password_confirm/<uidb64>/<token>/` | – | Set a new password (link valid 1 hour) |
| GET | `video/` | Cookie | List all ready videos, newest first (cached) |
| GET | `video/<id>/<resolution>/index.m3u8` | Cookie | HLS playlist (`480p`, `720p`, `1080p`) |
| GET | `video/<id>/<resolution>/<segment>/` | Cookie | HLS segment such as `000.ts` (trailing slash optional) |

Error messages of the auth endpoints are intentionally generic, e.g.
`{"detail": "Please check your input and try again."}`, so they do not reveal whether an account exists.

## Project structure

```text
videoflix_backend/
├── auth_app/            # users, registration, JWT cookies, password reset, emails
│   ├── api/             # serializers, views, urls
│   ├── templates/       # HTML and text email templates
│   └── tests/
├── video_app/           # videos, categories, HLS pipeline, streaming, caching
│   ├── api/             # serializers, views, urls
│   ├── signals.py       # queue processing, clean up files, invalidate cache
│   ├── tasks.py         # RQ jobs: thumbnail, HLS conversion, status
│   └── tests/
├── core/                # settings, root urls
├── planning/            # planning documents of the project
├── backend.Dockerfile, backend.entrypoint.sh, docker-compose.yml   # Docker setup
├── requirements.txt
└── setup.cfg, pytest.ini, conftest.py                              # flake8, coverage, pytest
```

## Running the tests

The tests run inside the backend container against PostgreSQL. Redis is not needed: the queue is
mocked and every test uses its own in-memory cache. Tests that call FFmpeg run because FFmpeg is
part of the image.

```bash
docker compose exec web pytest --cov
```

The current suite has 185 tests with 100 % line coverage of `auth_app`, `video_app` and `core`.

## Code quality

```bash
docker compose exec web flake8
```

- PEP 8 checked with flake8 (max. line length 120)
- Functions have at most 14 lines and a single responsibility
- Views only return responses; helpers live in `utils.py`, `emails.py` and `tasks.py`
- Modules, classes and functions are documented with docstrings

## Notes

- The frontend and the Docker files (`backend.Dockerfile`, `backend.entrypoint.sh`,
  `docker-compose.yml`) are provided by the Developer Akademie and are used unchanged.
- This project was created as part of the Developer Akademie backend course and is not
  intended for production use without further hardening (HTTPS, `DEBUG=False`, secure secrets).
