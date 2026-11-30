"""Helper functions for the authentication flows."""

from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

ACTIVATION_PAGE = 'pages/auth/activate.html'
PASSWORD_RESET_PAGE = 'pages/auth/confirm_password.html'


def encode_uid(user):
    """Return the base64 encoded primary key of a user."""
    return urlsafe_base64_encode(force_bytes(user.pk))


def decode_uid_to_user(uidb64):
    """Return the user for a base64 encoded primary key, or None."""
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return get_user_model().objects.filter(pk=int(user_id)).first()
    except (TypeError, ValueError, OverflowError):
        return None


def build_frontend_link(page_path, uidb64, token):
    """Build an absolute frontend link carrying uid and token as query."""
    query = urlencode({'uid': uidb64, 'token': token})
    return f'{settings.FRONTEND_URL}/{page_path.lstrip("/")}?{query}'


def activate_user(user):
    """Mark the user account as active."""
    user.is_active = True
    user.save(update_fields=['is_active'])


def _set_token_cookie(response, name, token, lifetime):
    """Store a token in an HttpOnly cookie that expires with the token."""
    response.set_cookie(
        name,
        str(token),
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def set_access_cookie(response, access_token):
    """Store the JWT access token in its HttpOnly cookie."""
    lifetime = settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']
    _set_token_cookie(response, settings.ACCESS_TOKEN_COOKIE_NAME, access_token, lifetime)


def set_refresh_cookie(response, refresh_token):
    """Store the JWT refresh token in its HttpOnly cookie."""
    lifetime = settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME']
    _set_token_cookie(response, settings.REFRESH_TOKEN_COOKIE_NAME, refresh_token, lifetime)


def set_auth_cookies(response, refresh_token):
    """Store a refresh token and its derived access token as cookies."""
    set_access_cookie(response, refresh_token.access_token)
    set_refresh_cookie(response, refresh_token)


def delete_auth_cookies(response):
    """Remove both JWT cookies from the client."""
    for name in (settings.ACCESS_TOKEN_COOKIE_NAME, settings.REFRESH_TOKEN_COOKIE_NAME):
        response.delete_cookie(name, samesite=settings.AUTH_COOKIE_SAMESITE)


def get_access_token_from_refresh(raw_refresh_token):
    """Return a new access token for a valid, not blacklisted refresh token."""
    try:
        return RefreshToken(raw_refresh_token).access_token
    except TokenError:
        return None


def blacklist_refresh_token(raw_refresh_token):
    """Blacklist a refresh token; already invalid tokens are ignored."""
    try:
        RefreshToken(raw_refresh_token).blacklist()
    except TokenError:
        return False
    return True


def get_user_for_reset_link(uidb64, token):
    """Return the user of a valid password reset link, otherwise None."""
    user = decode_uid_to_user(uidb64)
    if user is None or not default_token_generator.check_token(user, token):
        return None
    return user


def reset_user_password(user, password):
    """Store a new password for the user."""
    user.set_password(password)
    user.save(update_fields=['password'])
