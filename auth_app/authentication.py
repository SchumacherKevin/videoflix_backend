"""Authentication classes for the Videoflix API."""

from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate requests with the JWT access token from an HttpOnly cookie.

    The frontend never sees the token, so it is read from the cookie instead
    of the ``Authorization`` header.
    """

    def authenticate(self, request):
        """Return ``(user, token)`` for a valid cookie or None without cookie."""
        raw_token = request.COOKIES.get(settings.ACCESS_TOKEN_COOKIE_NAME)
        if raw_token is None:
            return None
        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token
