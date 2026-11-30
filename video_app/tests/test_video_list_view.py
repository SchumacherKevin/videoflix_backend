"""Tests for the video list endpoint."""

from datetime import timedelta

import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import AccessToken

from video_app.models import Video

VIDEO_LIST_URL = reverse('video_list')


def authenticate_with_cookie(api_client, user):
    """Put a valid access token cookie on the client, like after a login."""
    api_client.cookies['access_token'] = str(AccessToken.for_user(user))


def mark_ready(*videos):
    """Mark the given videos as fully processed."""
    Video.objects.filter(pk__in=[video.pk for video in videos]).update(status=Video.Status.READY)


def test_video_list_requires_cookie(api_client):
    response = api_client.get(VIDEO_LIST_URL)
    assert response.status_code == 401
    assert response['Content-Type'] == 'application/json'


@pytest.mark.django_db
def test_video_list_rejects_invalid_cookie(api_client):
    api_client.cookies['access_token'] = 'not-a-token'
    assert api_client.get(VIDEO_LIST_URL).status_code == 401


@pytest.mark.django_db
def test_video_list_returns_videos_like_api_docs(api_client, user, make_video):
    video = make_video(title='Movie Title')
    mark_ready(video)
    authenticate_with_cookie(api_client, user)
    response = api_client.get(VIDEO_LIST_URL)
    assert response.status_code == 200
    entry, = response.json()
    assert list(entry) == ['id', 'created_at', 'title', 'description', 'thumbnail_url', 'category']
    assert (entry['id'], entry['title'], entry['category']) == (video.pk, 'Movie Title', 'Drama')


@pytest.mark.django_db
def test_video_list_hides_unfinished_videos(api_client, user, make_video):
    ready = make_video(title='Ready')
    mark_ready(ready)
    for status in (Video.Status.PENDING, Video.Status.PROCESSING, Video.Status.FAILED):
        make_video(title=status, status=status)
    authenticate_with_cookie(api_client, user)
    assert [entry['id'] for entry in api_client.get(VIDEO_LIST_URL).json()] == [ready.pk]


@pytest.mark.django_db
def test_video_list_is_ordered_newest_first(api_client, user, make_video):
    older, newer = make_video(title='Older'), make_video(title='Newer')
    Video.objects.filter(pk=older.pk).update(created_at=newer.created_at - timedelta(days=1))
    mark_ready(older, newer)
    authenticate_with_cookie(api_client, user)
    assert [entry['title'] for entry in api_client.get(VIDEO_LIST_URL).json()] == ['Newer', 'Older']


@pytest.mark.django_db
def test_video_list_query_count_does_not_grow_with_videos(
        api_client, user, make_video, django_assert_max_num_queries):
    mark_ready(*(make_video(title=f'Video {number}') for number in range(3)))
    authenticate_with_cookie(api_client, user)
    with django_assert_max_num_queries(2):
        api_client.get(VIDEO_LIST_URL)
