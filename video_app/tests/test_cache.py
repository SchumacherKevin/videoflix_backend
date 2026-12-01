"""Tests for caching the video list."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from video_app.models import Video
from video_app.tasks import set_video_status, update_video
from video_app.utils import get_video_list_cache_key, invalidate_video_list_cache

VIDEO_LIST_URL = reverse('video_list')


@pytest.fixture
def ready_video(make_video):
    """Return a video that is visible in the video list."""
    video = make_video(title='Cached Title')
    set_video_status(video.pk, Video.Status.READY)
    return video


def video_queries(client, **extra):
    """Request the video list and return the response and the video table queries."""
    with CaptureQueriesContext(connection) as context:
        response = client.get(VIDEO_LIST_URL, **extra)
    return response, [query for query in context.captured_queries if 'video_app_video' in query['sql']]


def titles(client):
    """Return the titles currently delivered by the video list."""
    return [entry['title'] for entry in client.get(VIDEO_LIST_URL).json()]


def test_second_request_is_served_from_cache(auth_client, ready_video):
    _, first_queries = video_queries(auth_client)
    response, second_queries = video_queries(auth_client)
    assert len(first_queries) == 1
    assert second_queries == []
    assert response.json()[0]['title'] == 'Cached Title'


def test_each_host_gets_its_own_cache_entry(auth_client, ready_video, settings):
    settings.ALLOWED_HOSTS = ['testserver', 'localhost']
    update_video(ready_video.pk, thumbnail=f'videos/thumbnails/{ready_video.pk}.jpg')
    testserver_url = auth_client.get(VIDEO_LIST_URL).json()[0]['thumbnail_url']
    localhost_url = auth_client.get(VIDEO_LIST_URL, HTTP_HOST='localhost').json()[0]['thumbnail_url']
    assert testserver_url.startswith('http://testserver/')
    assert localhost_url.startswith('http://localhost/')


def test_ready_status_makes_video_visible(auth_client, make_video):
    video = make_video(title='New')
    assert titles(auth_client) == []
    set_video_status(video.pk, Video.Status.READY)
    assert titles(auth_client) == ['New']


def test_thumbnail_update_refreshes_list(auth_client, ready_video):
    assert auth_client.get(VIDEO_LIST_URL).json()[0]['thumbnail_url'] is None
    update_video(ready_video.pk, thumbnail=f'videos/thumbnails/{ready_video.pk}.jpg')
    assert auth_client.get(VIDEO_LIST_URL).json()[0]['thumbnail_url'].endswith(f'/{ready_video.pk}.jpg')


def test_saving_video_refreshes_list(auth_client, ready_video, django_capture_on_commit_callbacks):
    titles(auth_client)
    with django_capture_on_commit_callbacks(execute=True):
        video = Video.objects.get(pk=ready_video.pk)
        video.title = 'Renamed'
        video.save()
    assert titles(auth_client) == ['Renamed']


def test_deleting_video_refreshes_list(auth_client, ready_video, django_capture_on_commit_callbacks):
    titles(auth_client)
    with django_capture_on_commit_callbacks(execute=True):
        Video.objects.get(pk=ready_video.pk).delete()
    assert titles(auth_client) == []


def test_renaming_category_refreshes_list(auth_client, ready_video, category, django_capture_on_commit_callbacks):
    auth_client.get(VIDEO_LIST_URL)
    with django_capture_on_commit_callbacks(execute=True):
        category.name = 'Romance'
        category.save()
    assert auth_client.get(VIDEO_LIST_URL).json()[0]['category'] == 'Romance'


def test_uncommitted_change_keeps_cached_list(auth_client, ready_video, django_capture_on_commit_callbacks):
    titles(auth_client)
    with django_capture_on_commit_callbacks(execute=False):
        Video.objects.filter(pk=ready_video.pk).update(title='Not yet visible')
        Video.objects.get(pk=ready_video.pk).save()
    assert titles(auth_client) == ['Cached Title']


@pytest.mark.django_db
def test_invalidation_changes_cache_key():
    key_before = get_video_list_cache_key('testserver')
    invalidate_video_list_cache()
    assert get_video_list_cache_key('testserver') != key_before
