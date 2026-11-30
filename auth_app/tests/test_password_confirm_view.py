"""Tests for the password reset confirm endpoint."""

from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse

from auth_app.api.serializers import GENERIC_ERROR
from auth_app.api.views import INVALID_RESET_LINK
from auth_app.utils import encode_uid
from conftest import TEST_EMAIL, TEST_PASSWORD

NEW_PASSWORD = 'brandnewpassword'
SUCCESS_RESPONSE = {'detail': 'Your Password has been successfully reset.'}


def reset_url(user, uidb64=None, token=None):
    """Return the confirm URL; uid and token default to valid values."""
    uidb64 = uidb64 or encode_uid(user)
    token = token or default_token_generator.make_token(user)
    return reverse('password_confirm', kwargs={'uidb64': uidb64, 'token': token})


def confirm(api_client, url, new_password=NEW_PASSWORD, confirm_password=NEW_PASSWORD):
    """Post a new password to the confirm URL."""
    data = {'new_password': new_password, 'confirm_password': confirm_password}
    return api_client.post(url, data, format='json')


def login_status(api_client, password):
    """Return the status code of a login with the test email and given password."""
    return api_client.post(reverse('login'), {'email': TEST_EMAIL, 'password': password}, format='json').status_code


@pytest.mark.django_db
def test_valid_reset_sets_new_password(api_client, user):
    response = confirm(api_client, reset_url(user))
    assert response.status_code == 200
    assert response.json() == SUCCESS_RESPONSE
    assert login_status(api_client, NEW_PASSWORD) == 200
    assert login_status(api_client, TEST_PASSWORD) == 400


@pytest.mark.django_db
@pytest.mark.parametrize('new_password, confirm_password', [
    (NEW_PASSWORD, 'otherpassword'),
    ('short', 'short'),
])
def test_invalid_password_returns_generic_error(api_client, user, new_password, confirm_password):
    response = confirm(api_client, reset_url(user), new_password, confirm_password)
    assert response.status_code == 400
    assert response.json() == {'detail': GENERIC_ERROR}
    user.refresh_from_db()
    assert user.check_password(TEST_PASSWORD)


@pytest.mark.django_db
@pytest.mark.parametrize('uidb64, token', [(None, 'abc-123'), ('!!!', None)])
def test_invalid_link_is_rejected(api_client, user, uidb64, token):
    response = confirm(api_client, reset_url(user, uidb64=uidb64, token=token))
    assert response.status_code == 400
    assert response.json() == INVALID_RESET_LINK


@pytest.mark.django_db
def test_link_cannot_be_used_twice(api_client, user):
    url = reset_url(user)
    confirm(api_client, url)
    response = confirm(api_client, url, 'anotherpassword', 'anotherpassword')
    assert response.status_code == 400
    assert response.json() == INVALID_RESET_LINK


@pytest.mark.django_db
def test_link_expires_after_one_hour(api_client, user):
    two_hours_ago = datetime.now() - timedelta(hours=2)
    with patch.object(default_token_generator, '_now', return_value=two_hours_ago):
        token = default_token_generator.make_token(user)
    response = confirm(api_client, reset_url(user, token=token))
    assert response.json() == INVALID_RESET_LINK
