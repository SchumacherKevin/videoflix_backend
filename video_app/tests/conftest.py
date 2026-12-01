"""Shared fixtures for the video_app tests."""

from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework_simplejwt.tokens import AccessToken

from video_app.models import Category, Video


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    """Store uploaded files in a temporary directory instead of the project."""
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture(autouse=True)
def mock_enqueue():
    """Replace the RQ queue so tests never need a running Redis server."""
    with patch('video_app.tasks.django_rq.enqueue') as enqueue:
        yield enqueue


@pytest.fixture
def category(db):
    """Return a saved category."""
    return Category.objects.create(name='Drama')


@pytest.fixture
def make_video(category):
    """Return a factory that creates saved videos with a small dummy file."""
    def create(title='Movie Title', **fields):
        """Create a video in the test category with a small dummy upload."""
        upload = SimpleUploadedFile('clip.mp4', b'data', content_type='video/mp4')
        return Video.objects.create(
            title=title, description='Description', category=category, video_file=upload, **fields,
        )
    return create


@pytest.fixture
def auth_client(api_client, user):
    """Return an API client carrying a valid access token cookie, like after login."""
    api_client.cookies['access_token'] = str(AccessToken.for_user(user))
    return api_client
