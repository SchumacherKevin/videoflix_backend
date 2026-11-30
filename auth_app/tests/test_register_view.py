"""Tests for the registration endpoint."""

from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from auth_app.api.serializers import GENERIC_ERROR
from auth_app.emails import send_activation_email
from auth_app.tokens import account_activation_token
from auth_app.utils import encode_uid
from conftest import TEST_EMAIL

REGISTER_URL = reverse('register')
ENQUEUE_PATH = 'auth_app.emails.django_rq.enqueue'


def registration_data(**overrides):
    """Return valid registration data, optionally overridden."""
    data = {'email': 'new@example.com', 'password': 'securepassword', 'confirmed_password': 'securepassword'}
    data.update(overrides)
    return data


def post_registration(api_client, capture_callbacks, data):
    """Post registration data and run on_commit callbacks with a mocked queue."""
    with patch(ENQUEUE_PATH) as enqueue, capture_callbacks(execute=True):
        response = api_client.post(REGISTER_URL, data, format='json')
    return response, enqueue


@pytest.mark.django_db
def test_register_returns_user_and_token(api_client, django_capture_on_commit_callbacks):
    response, _ = post_registration(api_client, django_capture_on_commit_callbacks, registration_data())
    assert response.status_code == 201
    assert response['Content-Type'] == 'application/json'
    user = get_user_model().objects.get(email='new@example.com')
    assert response.json() == {'user': {'id': user.id, 'email': user.email}, 'token': response.json()['token']}
    assert account_activation_token.check_token(user, response.json()['token'])


@pytest.mark.django_db
def test_register_creates_inactive_user(api_client, django_capture_on_commit_callbacks):
    post_registration(api_client, django_capture_on_commit_callbacks, registration_data())
    assert get_user_model().objects.get(email='new@example.com').is_active is False


@pytest.mark.django_db
def test_register_queues_activation_email(api_client, django_capture_on_commit_callbacks):
    response, enqueue = post_registration(api_client, django_capture_on_commit_callbacks, registration_data())
    user = get_user_model().objects.get(email='new@example.com')
    token = response.json()['token']
    enqueue.assert_called_once_with(send_activation_email, user.pk, encode_uid(user), token)


@pytest.mark.django_db
def test_register_duplicate_email_returns_generic_error(api_client, django_capture_on_commit_callbacks, user):
    data = registration_data(email=TEST_EMAIL)
    response, enqueue = post_registration(api_client, django_capture_on_commit_callbacks, data)
    assert response.status_code == 400
    assert response.json() == {'email': [GENERIC_ERROR]}
    enqueue.assert_not_called()


@pytest.mark.django_db
def test_register_password_mismatch_returns_400(api_client, django_capture_on_commit_callbacks):
    data = registration_data(confirmed_password='otherpassword')
    response, enqueue = post_registration(api_client, django_capture_on_commit_callbacks, data)
    assert response.status_code == 400
    assert response.json() == {'non_field_errors': [GENERIC_ERROR]}
    assert not get_user_model().objects.exists()
    enqueue.assert_not_called()
