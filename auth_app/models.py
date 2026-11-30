"""Database models of the auth_app."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """User model that uses a unique email address for login.

    The ``username`` field is kept for compatibility with Django's
    ``create_superuser`` (used by the Docker entrypoint) and is set to the
    email address on registration.
    """

    email = models.EmailField(unique=True)

    def __str__(self):
        """Return the email address as readable representation."""
        return self.email
