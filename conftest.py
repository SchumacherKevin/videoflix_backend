"""Shared pytest fixtures for all apps."""

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

TEST_EMAIL = 'test@example.com'
TEST_PASSWORD = 'testpassword123'


@pytest.fixture(autouse=True)
def plain_static_storage(settings):
    """Avoid the WhiteNoise manifest in tests, where collectstatic never ran."""
    settings.STORAGES = {
        **settings.STORAGES,
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    }


@pytest.fixture(autouse=True)
def isolated_cache(settings):
    """Use an empty in-memory cache per test instead of the shared Redis."""
    settings.CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    """Return an unauthenticated DRF test client."""
    return APIClient()


@pytest.fixture
def user(django_user_model):
    """Create and return an active user with known credentials."""
    return django_user_model.objects.create_user(
        username=TEST_EMAIL,
        email=TEST_EMAIL,
        password=TEST_PASSWORD,
    )
