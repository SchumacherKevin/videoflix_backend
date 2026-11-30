"""Smoke tests verifying the basic project setup."""

from django.contrib.auth import get_user_model

from auth_app.models import CustomUser


def test_custom_user_model_is_active():
    """The project uses the CustomUser model as user model."""
    assert get_user_model() is CustomUser
