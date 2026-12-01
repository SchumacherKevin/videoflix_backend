"""Tests for the auth_app models."""

from auth_app.models import CustomUser


def test_custom_user_str_returns_email():
    assert str(CustomUser(username='jane@example.com', email='jane@example.com')) == 'jane@example.com'
