"""Tests for the video_app serializers."""

import pytest
from rest_framework.test import APIRequestFactory

from video_app.api.serializers import VideoListSerializer
from video_app.models import Video


def serialize(video, with_request=True):
    """Serialize a fresh copy of the video, optionally with a request in the context."""
    context = {'request': APIRequestFactory().get('/api/video/')} if with_request else {}
    return VideoListSerializer(Video.objects.get(pk=video.pk), context=context).data


def add_thumbnail(video):
    """Store a thumbnail name on the video like the processing job does."""
    Video.objects.filter(pk=video.pk).update(thumbnail=f'videos/thumbnails/{video.pk}.jpg')


@pytest.mark.django_db
def test_video_list_serializer_fields_match_api_docs(make_video):
    data = serialize(make_video(title='Movie Title'))
    assert list(data) == ['id', 'created_at', 'title', 'description', 'thumbnail_url', 'category']
    assert data['title'] == 'Movie Title'
    assert data['category'] == 'Drama'


@pytest.mark.django_db
def test_thumbnail_url_is_absolute(make_video):
    video = make_video()
    add_thumbnail(video)
    assert serialize(video)['thumbnail_url'] == f'http://testserver/media/videos/thumbnails/{video.pk}.jpg'


@pytest.mark.django_db
def test_thumbnail_url_without_request_is_relative(make_video):
    video = make_video()
    add_thumbnail(video)
    assert serialize(video, with_request=False)['thumbnail_url'] == f'/media/videos/thumbnails/{video.pk}.jpg'


@pytest.mark.django_db
def test_missing_thumbnail_is_none(make_video):
    assert serialize(make_video())['thumbnail_url'] is None
