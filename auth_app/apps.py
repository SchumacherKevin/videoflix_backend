"""App configuration of the auth_app."""

from django.apps import AppConfig


class AuthAppConfig(AppConfig):
    """Configure the auth_app that handles registration, login and passwords."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'auth_app'
