"""Tests for the cookie based token refresh endpoint."""

import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

REFRESH_URL = reverse('token_refresh')
MISSING_RESPONSE = {'detail': 'Refresh token missing.'}
INVALID_RESPONSE = {'detail': 'Invalid refresh token.'}


def refresh_with_cookie(api_client, value):
    """Send a refresh request carrying the given refresh cookie value."""
    api_client.cookies['refresh_token'] = str(value)
    return api_client.post(REFRESH_URL)


def test_refresh_without_cookie_returns_400(api_client):
    response = api_client.post(REFRESH_URL)
    assert response.status_code == 400
    assert response.json() == MISSING_RESPONSE


@pytest.mark.django_db
def test_refresh_with_garbage_cookie_returns_401(api_client):
    response = refresh_with_cookie(api_client, 'not-a-token')
    assert response.status_code == 401
    assert response.json() == INVALID_RESPONSE


@pytest.mark.django_db
def test_access_token_is_not_accepted_as_refresh_token(api_client, user):
    response = refresh_with_cookie(api_client, AccessToken.for_user(user))
    assert response.status_code == 401


@pytest.mark.django_db
def test_blacklisted_refresh_token_returns_401(api_client, user):
    refresh_token = RefreshToken.for_user(user)
    refresh_token.blacklist()
    response = refresh_with_cookie(api_client, refresh_token)
    assert response.status_code == 401
    assert response.json() == INVALID_RESPONSE


@pytest.mark.django_db
def test_valid_refresh_token_sets_new_access_cookie(api_client, user):
    response = refresh_with_cookie(api_client, RefreshToken.for_user(user))
    assert response.status_code == 200
    assert response.json()['detail'] == 'Token refreshed'
    access_cookie = response.cookies['access_token']
    assert access_cookie['httponly']
    assert access_cookie.value == response.json()['access']
    assert AccessToken(access_cookie.value)['user_id'] == str(user.pk)
    assert 'refresh_token' not in response.cookies
