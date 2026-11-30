"""Tests for the login endpoint."""

import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken

from auth_app.api.serializers import GENERIC_ERROR
from conftest import TEST_EMAIL, TEST_PASSWORD

LOGIN_URL = reverse('login')


def login(api_client, email=TEST_EMAIL, password=TEST_PASSWORD):
    """Post login credentials and return the response."""
    return api_client.post(LOGIN_URL, {'email': email, 'password': password}, format='json')


@pytest.fixture
def inactive_user(django_user_model):
    """Create a user that has not activated the account yet."""
    return django_user_model.objects.create_user(
        username='inactive@example.com', email='inactive@example.com', password=TEST_PASSWORD, is_active=False,
    )


@pytest.mark.django_db
def test_login_returns_user_data(api_client, user):
    response = login(api_client)
    assert response.status_code == 200
    assert response.json() == {'detail': 'Login successful', 'user': {'id': user.id, 'username': user.email}}


@pytest.mark.django_db
def test_login_sets_httponly_token_cookies(api_client, user):
    cookies = login(api_client).cookies
    assert cookies['access_token']['httponly'] and cookies['refresh_token']['httponly']
    assert AccessToken(cookies['access_token'].value)['user_id'] == str(user.pk)


@pytest.mark.django_db
def test_login_email_is_case_insensitive(api_client, user):
    response = login(api_client, email=f'  {TEST_EMAIL.upper()} ')
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize('email, password', [
    (TEST_EMAIL, 'wrongpassword'),
    ('inactive@example.com', TEST_PASSWORD),
    ('unknown@example.com', TEST_PASSWORD),
    ('', ''),
])
def test_invalid_login_returns_generic_error(api_client, user, inactive_user, email, password):
    response = login(api_client, email=email, password=password)
    assert response.status_code == 400
    assert response.json() == {'detail': GENERIC_ERROR}
    assert 'access_token' not in response.cookies
    assert 'refresh_token' not in response.cookies
