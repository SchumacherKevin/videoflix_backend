"""Tests for the password reset request endpoint."""

from unittest.mock import patch

import pytest
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse

from auth_app.api.serializers import GENERIC_ERROR
from auth_app.api.views import PASSWORD_RESET_MESSAGE
from auth_app.emails import request_password_reset, send_password_reset_email
from auth_app.utils import encode_uid
from conftest import TEST_EMAIL, TEST_PASSWORD

RESET_URL = reverse('password_reset')
ENQUEUE_PATH = 'auth_app.emails.django_rq.enqueue'
SUCCESS_RESPONSE = {'detail': PASSWORD_RESET_MESSAGE}


def post_reset(api_client, capture_callbacks, email):
    """Request a reset for the email and run on_commit callbacks with a mocked queue."""
    with patch(ENQUEUE_PATH) as enqueue, capture_callbacks(execute=True):
        response = api_client.post(RESET_URL, {'email': email}, format='json')
    return response, enqueue


@pytest.fixture
def inactive_user(django_user_model):
    """Create a user that has not activated the account yet."""
    return django_user_model.objects.create_user(
        username='inactive@example.com', email='inactive@example.com', password=TEST_PASSWORD, is_active=False,
    )


@pytest.mark.django_db
def test_active_user_gets_reset_email_queued(api_client, django_capture_on_commit_callbacks, user):
    response, enqueue = post_reset(api_client, django_capture_on_commit_callbacks, TEST_EMAIL)
    assert response.status_code == 200
    assert response.json() == SUCCESS_RESPONSE
    job_function, user_id, uidb64, token = enqueue.call_args.args
    assert (job_function, user_id, uidb64) == (send_password_reset_email, user.pk, encode_uid(user))
    assert default_token_generator.check_token(user, token)


@pytest.mark.django_db
def test_reset_email_lookup_is_case_insensitive(api_client, django_capture_on_commit_callbacks, user):
    _, enqueue = post_reset(api_client, django_capture_on_commit_callbacks, TEST_EMAIL.upper())
    enqueue.assert_called_once()


@pytest.mark.django_db
@pytest.mark.parametrize('email', ['inactive@example.com', 'unknown@example.com'])
def test_no_email_for_inactive_or_unknown_user(api_client, django_capture_on_commit_callbacks, inactive_user, email):
    response, enqueue = post_reset(api_client, django_capture_on_commit_callbacks, email)
    assert response.status_code == 200
    assert response.json() == SUCCESS_RESPONSE
    enqueue.assert_not_called()


@pytest.mark.django_db
@pytest.mark.parametrize('email', ['', 'not-an-email'])
def test_invalid_email_returns_generic_error(api_client, django_capture_on_commit_callbacks, email):
    response, enqueue = post_reset(api_client, django_capture_on_commit_callbacks, email)
    assert response.status_code == 400
    assert response.json() == {'detail': GENERIC_ERROR}
    enqueue.assert_not_called()


@pytest.mark.django_db
def test_request_password_reset_reports_whether_mail_was_queued(user):
    with patch(ENQUEUE_PATH):
        assert request_password_reset(TEST_EMAIL) is True
        assert request_password_reset('unknown@example.com') is False
