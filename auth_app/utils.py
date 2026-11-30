"""Helper functions for the authentication flows."""

from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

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
