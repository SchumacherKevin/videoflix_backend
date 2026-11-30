"""Tests for the video_app models."""

from datetime import timedelta

import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError

from video_app.models import Category, Video


def test_category_str_returns_name():
    assert str(Category(name='Drama')) == 'Drama'


@pytest.mark.django_db
def test_categories_are_ordered_by_name():
    Category.objects.create(name='Romance')
    Category.objects.create(name='Action')
    assert list(Category.objects.values_list('name', flat=True)) == ['Action', 'Romance']


@pytest.mark.django_db
def test_category_name_is_unique():
    Category.objects.create(name='Drama')
    with pytest.raises(IntegrityError):
        Category.objects.create(name='Drama')


def test_video_str_returns_title():
    assert str(Video(title='Movie Title')) == 'Movie Title'


@pytest.mark.django_db
def test_new_video_is_pending(make_video):
    assert make_video().status == Video.Status.PENDING


@pytest.mark.django_db
def test_video_file_is_stored_under_originals(make_video, media_root):
    video = make_video()
    assert video.video_file.name.startswith('videos/originals/')
    assert (media_root / video.video_file.name).is_file()


@pytest.mark.django_db
def test_videos_are_ordered_newest_first(make_video):
    older = make_video(title='Older')
    newer = make_video(title='Newer')
    Video.objects.filter(pk=older.pk).update(created_at=newer.created_at - timedelta(days=1))
    assert list(Video.objects.all()) == [newer, older]


@pytest.mark.django_db
def test_category_with_videos_cannot_be_deleted(make_video, category):
    make_video()
    with pytest.raises(ProtectedError):
        category.delete()


@pytest.mark.django_db
def test_category_lists_its_videos(make_video, category):
    video = make_video()
    assert list(category.videos.all()) == [video]
