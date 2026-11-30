"""Tests for the video_app models."""

import pytest
from django.db import IntegrityError

from video_app.models import Category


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
