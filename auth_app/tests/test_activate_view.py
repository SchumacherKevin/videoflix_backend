"""Tests for the account activation endpoint."""

from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse

from auth_app.models import CustomUser
from auth_app.tokens import account_activation_token
from auth_app.utils import encode_uid

SUCCESS_RESPONSE = {'message': 'Account successfully activated.'}
FAILURE_RESPONSE = {'message': 'Activation failed.'}


@pytest.fixture
def inactive_user(django_user_model):
    """Create a registered user that is not activated yet."""
    return django_user_model.objects.create_user(
        username='new@example.com', email='new@example.com', password='securepassword', is_active=False,
    )


def activation_url(uidb64, token):
    """Return the activation URL for the given uid and token."""
    return reverse('activate', kwargs={'uidb64': uidb64, 'token': token})


def valid_activation_url(user):
    """Return a working activation URL for the given user."""
    return activation_url(encode_uid(user), account_activation_token.make_token(user))


@pytest.mark.django_db
def test_valid_link_activates_account(api_client, inactive_user):
    response = api_client.get(valid_activation_url(inactive_user))
    assert response.status_code == 200
    assert response.json() == SUCCESS_RESPONSE
    inactive_user.refresh_from_db()
    assert inactive_user.is_active


@pytest.mark.django_db
def test_link_can_only_be_used_once(api_client, inactive_user):
    url = valid_activation_url(inactive_user)
    api_client.get(url)
    response = api_client.get(url)
    assert response.status_code == 400
    assert response.json() == FAILURE_RESPONSE


@pytest.mark.django_db
def test_invalid_token_keeps_account_inactive(api_client, inactive_user):
    response = api_client.get(activation_url(encode_uid(inactive_user), 'abc-123'))
    assert response.status_code == 400
    inactive_user.refresh_from_db()
    assert not inactive_user.is_active


@pytest.mark.django_db
@pytest.mark.parametrize('uidb64', [encode_uid(CustomUser(pk=999)), '!!!'])
def test_unknown_or_broken_uid_fails(api_client, inactive_user, uidb64):
    token = account_activation_token.make_token(inactive_user)
    response = api_client.get(activation_url(uidb64, token))
    assert response.status_code == 400
    assert response.json() == FAILURE_RESPONSE


@pytest.mark.django_db
def test_expired_token_fails(api_client, inactive_user):
    four_days_ago = datetime.now() - timedelta(days=4)
    with patch.object(account_activation_token, '_now', return_value=four_days_ago):
        token = account_activation_token.make_token(inactive_user)
    response = api_client.get(activation_url(encode_uid(inactive_user), token))
    assert response.status_code == 400
