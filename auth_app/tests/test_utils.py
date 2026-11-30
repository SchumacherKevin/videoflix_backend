"""Tests for the auth_app helper functions."""

import pytest

from auth_app.models import CustomUser
from auth_app.utils import (
    ACTIVATION_PAGE,
    activate_user,
    build_frontend_link,
    decode_uid_to_user,
    encode_uid,
)


def test_encode_uid_returns_base64_primary_key():
    user = CustomUser(pk=42)
    assert encode_uid(user) == 'NDI'


def test_build_frontend_link_contains_page_uid_and_token(settings):
    settings.FRONTEND_URL = 'http://127.0.0.1:5500'
    link = build_frontend_link(ACTIVATION_PAGE, 'NDI', 'abc-123')
    assert link == 'http://127.0.0.1:5500/pages/auth/activate.html?uid=NDI&token=abc-123'


@pytest.mark.parametrize('uidb64', ['', '!!!', 'bm90LWEtbnVtYmVy'])
def test_decode_uid_returns_none_for_invalid_input(uidb64):
    assert decode_uid_to_user(uidb64) is None


@pytest.mark.django_db
def test_decode_uid_returns_existing_user(user):
    assert decode_uid_to_user(encode_uid(user)) == user


@pytest.mark.django_db
def test_decode_uid_returns_none_for_unknown_user():
    assert decode_uid_to_user(encode_uid(CustomUser(pk=999))) is None


@pytest.mark.django_db
def test_activate_user_sets_account_active(django_user_model):
    inactive = django_user_model.objects.create_user(
        username='x@example.com', email='x@example.com', password='securepassword', is_active=False,
    )
    activate_user(inactive)
    inactive.refresh_from_db()
    assert inactive.is_active
