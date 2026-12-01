"""Tests for the video list endpoint."""

from datetime import timedelta

import pytest
from django.urls import reverse

from video_app.models import Video

VIDEO_LIST_URL = reverse('video_list')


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
def test_video_list_returns_videos_like_api_docs(auth_client, make_video):
    video = make_video(title='Movie Title')
    mark_ready(video)
    response = auth_client.get(VIDEO_LIST_URL)
    assert response.status_code == 200
    entry, = response.json()
    assert list(entry) == ['id', 'created_at', 'title', 'description', 'thumbnail_url', 'category']
    assert (entry['id'], entry['title'], entry['category']) == (video.pk, 'Movie Title', 'Drama')


@pytest.mark.django_db
def test_video_list_hides_unfinished_videos(auth_client, make_video):
    ready = make_video(title='Ready')
    mark_ready(ready)
    for status in (Video.Status.PENDING, Video.Status.PROCESSING, Video.Status.FAILED):
        make_video(title=status, status=status)
    assert [entry['id'] for entry in auth_client.get(VIDEO_LIST_URL).json()] == [ready.pk]


@pytest.mark.django_db
def test_video_list_is_ordered_newest_first(auth_client, make_video):
    older, newer = make_video(title='Older'), make_video(title='Newer')
    Video.objects.filter(pk=older.pk).update(created_at=newer.created_at - timedelta(days=1))
    mark_ready(older, newer)
    assert [entry['title'] for entry in auth_client.get(VIDEO_LIST_URL).json()] == ['Newer', 'Older']


@pytest.mark.django_db
def test_video_list_query_count_does_not_grow_with_videos(
        auth_client, make_video, django_assert_max_num_queries):
    mark_ready(*(make_video(title=f'Video {number}') for number in range(3)))
    with django_assert_max_num_queries(2):
        auth_client.get(VIDEO_LIST_URL)
