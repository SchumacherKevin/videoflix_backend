"""Tests for the video_app admin configuration."""

import pytest
from django.urls import reverse


@pytest.mark.django_db
@pytest.mark.parametrize('url_name', [
    'admin:video_app_video_changelist',
    'admin:video_app_video_add',
    'admin:video_app_category_changelist',
])
def test_admin_pages_load(admin_client, url_name):
    assert admin_client.get(reverse(url_name)).status_code == 200
