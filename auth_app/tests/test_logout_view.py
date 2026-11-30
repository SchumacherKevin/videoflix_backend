"""Tests for the logout endpoint."""

import pytest
from django.urls import reverse

from auth_app.api.views import LOGOUT_MESSAGE
from conftest import TEST_EMAIL, TEST_PASSWORD

LOGOUT_URL = reverse('logout')
REFRESH_URL = reverse('token_refresh')


def login(api_client):
    """Log the test user in so the client carries both JWT cookies."""
    api_client.post(reverse('login'), {'email': TEST_EMAIL, 'password': TEST_PASSWORD}, format='json')
    return api_client.cookies['refresh_token'].value


def assert_cookies_deleted(response):
    """Assert that both JWT cookies are emptied and expired."""
    for name in ('access_token', 'refresh_token'):
        assert response.cookies[name].value == ''
        assert response.cookies[name]['max-age'] == 0


def test_logout_without_cookie_returns_400(api_client):
    response = api_client.post(LOGOUT_URL)
    assert response.status_code == 400
    assert response.json() == {'detail': 'Refresh token missing.'}


@pytest.mark.django_db
def test_logout_deletes_cookies(api_client, user):
    login(api_client)
    response = api_client.post(LOGOUT_URL)
    assert response.status_code == 200
    assert response.json() == {'detail': LOGOUT_MESSAGE}
    assert_cookies_deleted(response)


@pytest.mark.django_db
def test_refresh_token_is_invalid_after_logout(api_client, user):
    old_refresh_token = login(api_client)
    api_client.post(LOGOUT_URL)
    api_client.cookies['refresh_token'] = old_refresh_token
    assert api_client.post(REFRESH_URL).status_code == 401


@pytest.mark.django_db
def test_logout_with_invalid_cookie_still_deletes_cookies(api_client):
    api_client.cookies['refresh_token'] = 'not-a-token'
    response = api_client.post(LOGOUT_URL)
    assert response.status_code == 200
    assert_cookies_deleted(response)
