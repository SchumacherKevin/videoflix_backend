# Anforderungen

## 1. API-Vertrag (aus „Endpoint Dokumentation.pdf“)

### Authentication
| Methode | Pfad | Body | Erfolg | Fehler | Auth |
| :-- | :-- | :-- | :-- | :-- | :-- |
| POST | `/api/register/` | `email`, `password`, `confirmed_password` | **201** `{"user": {"id", "email"}, "token": "<activation_token>"}` | 400 (allgemeine Meldung) | keine |
| GET | `/api/activate/<uidb64>/<token>/` | – | **200** `{"message": "Account successfully activated."}` | 400 | keine |
| POST | `/api/login/` | `email`, `password` | **200** `{"detail": "Login successful", "user": {"id", "username"}}` + Cookies `access_token`, `refresh_token` (HttpOnly) | 400 (allgemein, auch bei inaktivem User) | keine |
| POST | `/api/logout/` | – | **200** `{"detail": "Logout successful! All tokens will be deleted. Refresh token is now invalid."}`, Cookies gelöscht, Refresh-Token auf Blacklist | 400 Refresh-Cookie fehlt | Refresh-Cookie |
| POST | `/api/token/refresh/` | – | **200** `{"detail": "Token refreshed", "access": "<token>"}` + neuer `access_token`-Cookie | 400 Cookie fehlt, 401 ungültig | Refresh-Cookie |
| POST | `/api/password_reset/` | `email` | **200** `{"detail": "An email has been sent to reset your password."}` | – (immer 200, siehe D16) | keine |
| POST | `/api/password_confirm/<uidb64>/<token>/` | `new_password`, `confirm_password` | **200** `{"detail": "Your Password has been successfully reset."}` | 400 | keine |

### Video
| Methode | Pfad | Erfolg | Fehler | Auth |
| :-- | :-- | :-- | :-- | :-- |
| GET | `/api/video/` | **200** Liste `[{"id", "created_at", "title", "description", "thumbnail_url", "category"}]`, sortiert `created_at` DESC | 401, 500 | JWT-Cookie |
| GET | `/api/video/<int:movie_id>/<str:resolution>/index.m3u8` | **200** `application/vnd.apple.mpegurl` | 404 | JWT-Cookie |
| GET | `/api/video/<int:movie_id>/<str:resolution>/<str:segment>/` (+ ohne `/`) | **200** `video/MP2T` | 404 | JWT-Cookie |

Erlaubte Auflösungen: `480p`, `720p`, `1080p`. Segmentname: `^\d{3}\.ts$`.

## 2. Frontend-Vertrag (aus `videoflix_frontend/`)
- Frontend läuft via Live Server auf `http://127.0.0.1:5500`.
- Alle Requests mit `credentials: 'include'`, JSON-Body, **kein** CSRF-Token, **kein** Authorization-Header.
- Registrierung: Feldnamen `email`, `password`, `confirmed_password`; Frontend prüft Passwortlänge > 7.
- Aktivierung: Frontend liest `?uid=&token=` und ruft `GET activate/<uid>/<token>/`; zeigt `result.message`.
- Passwort-Reset: Frontend liest `?uid=&token=` und sendet `new_password`, `confirm_password`.
- Logout: `POST logout/` aus `shared/js/header.js`.
- Token-Refresh: `POST token/refresh/` alle 20 Minuten.
- Player: Hls.js, `xhr.withCredentials = true`, URL `video/<id>/<res>/index.m3u8`, Start immer mit `480p`.
- E-Mail-Designvorlagen: `EmailTemplates_Backend/Designvorlage confirm_email Videoflix.png`, `…password_reset….png`, `Logo.svg`.

## 3. Definition of Done (aus „Videoflix Checkliste.pdf“)

### Technik
- [ ] Funktionen max. **14 Zeilen**, genau eine Aufgabe, `snake_case`
- [ ] Sprechende Namen, keine ungenutzten Variablen/Funktionen, kein auskommentierter Code
- [ ] Dokumentation vorhanden, aussagekräftige `README.md`
- [ ] `views.py` enthält nur Views, die eine Response zurückgeben; Helfer in `utils.py`/`functions.py`
- [ ] PEP 8
- [ ] DRF-REST-API, getrennt vom Frontend
- [ ] Aufwendige Tasks im Hintergrund mit **Django RQ**
- [ ] **Redis** als Caching-Layer
- [ ] **PostgreSQL** statt SQLite
- [ ] Startbar komplett über Docker (`docker compose up --build`)
- [ ] Docker-Dateien der DA unverändert
- [ ] Im Repo liegt nur das Backend

### User Stories (Backend-Anteil)
- [ ] **US1 Registrierung:** User anlegen (inaktiv), Duplikat prüfen, Aktivierungsmail mit Link aufs Frontend, Design nach Vorlage, allgemeine Fehlermeldungen
- [ ] **US2 Login:** Daten prüfen, bei falschen Daten/inaktivem User passende (allgemeine) Response
- [ ] **US3 Logout:** Cookies löschen, Refresh-Token ungültig, Response
- [ ] **US4 Passwort zurücksetzen:** Mail mit Link aufs Frontend (responsive, nach Vorlage), keine Auskunft über Existenz des Kontos, neues Passwort speichern
- [ ] **US5 Dashboard:** `.m3u8`/`.ts` ausliefern, Thumbnail vorhanden, sortiert nach Erstellungsdatum DESC, nach Genre gruppierbar
- [ ] **US6 Wiedergabe:** 480p, 720p, 1080p bereitstellen
- [ ] **US7 Rechtliches:** nur Frontend (keine Backend-Aufgabe)
