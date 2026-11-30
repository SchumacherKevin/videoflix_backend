"""Tests for the account activation token generator."""

from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from auth_app.models import CustomUser
from auth_app.tokens import AccountActivationTokenGenerator

NOW = datetime(2026, 1, 1, 12, 0)


@pytest.fixture
def generator():
    """Return a fresh activation token generator."""
    return AccountActivationTokenGenerator()


@pytest.fixture
def inactive_user():
    """Return an unsaved, inactive user with a fixed primary key."""
    return CustomUser(pk=1, email='new@example.com', username='new@example.com', is_active=False)


def make_token_at(generator, user, moment):
    """Create a token as if it was generated at the given moment."""
    with patch.object(generator, '_now', return_value=moment):
        return generator.make_token(user)


def check_token_at(generator, user, token, moment):
    """Check a token as if it was checked at the given moment."""
    with patch.object(generator, '_now', return_value=moment):
        return generator.check_token(user, token)


def test_token_is_valid_for_inactive_user(generator, inactive_user):
    token = make_token_at(generator, inactive_user, NOW)
    assert check_token_at(generator, inactive_user, token, NOW)


def test_token_is_invalid_after_activation(generator, inactive_user):
    token = make_token_at(generator, inactive_user, NOW)
    inactive_user.is_active = True
    assert not check_token_at(generator, inactive_user, token, NOW)


def test_tampered_token_is_invalid(generator, inactive_user):
    token = make_token_at(generator, inactive_user, NOW)
    assert not check_token_at(generator, inactive_user, token + 'x', NOW)


@pytest.mark.parametrize('token', ['', 'no-dash-format', 'invalid', None])
def test_malformed_token_is_invalid(generator, inactive_user, token):
    assert not generator.check_token(inactive_user, token)


def test_token_outlives_password_reset_timeout(generator, inactive_user):
    token = make_token_at(generator, inactive_user, NOW)
    assert check_token_at(generator, inactive_user, token, NOW + timedelta(days=2))


def test_token_expires_after_three_days(generator, inactive_user):
    token = make_token_at(generator, inactive_user, NOW)
    later = NOW + timedelta(days=3, seconds=1)
    assert not check_token_at(generator, inactive_user, token, later)
