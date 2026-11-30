"""Tests for the auth_app helper functions."""

import pytest
from django.contrib.auth.tokens import default_token_generator
from rest_framework.response import Response
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.models import CustomUser
from auth_app.utils import (
    ACTIVATION_PAGE,
    activate_user,
    blacklist_refresh_token,
    build_frontend_link,
    decode_uid_to_user,
    delete_auth_cookies,
    encode_uid,
    get_access_token_from_refresh,
    get_user_for_reset_link,
    reset_user_password,
    set_access_cookie,
    set_auth_cookies,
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


@pytest.fixture
def refresh_token(user):
    """Return a refresh token for the active test user."""
    return RefreshToken.for_user(user)


@pytest.mark.django_db
def test_set_auth_cookies_sets_httponly_cookies(refresh_token):
    response = Response()
    set_auth_cookies(response, refresh_token)
    access, refresh = response.cookies['access_token'], response.cookies['refresh_token']
    assert refresh.value == str(refresh_token)
    assert access.value and access.value != refresh.value
    assert access['httponly'] and refresh['httponly']
    assert access['samesite'] == refresh['samesite'] == 'Lax'
    assert (access['max-age'], refresh['max-age']) == (1800, 86400)


@pytest.mark.django_db
@pytest.mark.parametrize('secure', [True, False])
def test_cookie_secure_flag_follows_settings(settings, refresh_token, secure):
    settings.AUTH_COOKIE_SECURE = secure
    response = Response()
    set_access_cookie(response, refresh_token.access_token)
    assert bool(response.cookies['access_token']['secure']) is secure


def test_delete_auth_cookies_expires_both_cookies():
    response = Response()
    delete_auth_cookies(response)
    for name in ('access_token', 'refresh_token'):
        assert response.cookies[name].value == ''
        assert response.cookies[name]['max-age'] == 0


@pytest.mark.django_db
def test_get_access_token_from_refresh_returns_access_token(refresh_token):
    access_token = get_access_token_from_refresh(str(refresh_token))
    assert access_token['token_type'] == 'access'


@pytest.mark.django_db
def test_get_access_token_from_refresh_rejects_invalid_token():
    assert get_access_token_from_refresh('not-a-token') is None


@pytest.mark.django_db
def test_blacklist_refresh_token_blacklists_valid_token(refresh_token):
    assert blacklist_refresh_token(str(refresh_token)) is True
    assert BlacklistedToken.objects.filter(token__jti=refresh_token['jti']).exists()


@pytest.mark.django_db
def test_blacklist_refresh_token_ignores_invalid_token():
    assert blacklist_refresh_token('not-a-token') is False


@pytest.mark.django_db
def test_get_user_for_reset_link_checks_token(user):
    uidb64 = encode_uid(user)
    assert get_user_for_reset_link(uidb64, default_token_generator.make_token(user)) == user
    assert get_user_for_reset_link(uidb64, 'abc-123') is None


@pytest.mark.django_db
def test_reset_user_password_stores_new_password(user):
    reset_user_password(user, 'brandnewpassword')
    user.refresh_from_db()
    assert user.check_password('brandnewpassword')
