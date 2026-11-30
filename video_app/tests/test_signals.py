"""Tests for the video_app signal handlers."""

import pytest

from video_app.models import Video
from video_app.tasks import PROCESSING_TIMEOUT, process_video


@pytest.mark.django_db
def test_new_video_queues_processing(make_video, mock_enqueue, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        video = make_video()
    mock_enqueue.assert_called_once_with(process_video, video.pk, job_timeout=PROCESSING_TIMEOUT)


@pytest.mark.django_db
def test_saving_existing_video_does_not_queue_again(make_video, mock_enqueue, django_capture_on_commit_callbacks):
    video = make_video()
    with django_capture_on_commit_callbacks(execute=True):
        video.title = 'New Title'
        video.save()
        Video.objects.filter(pk=video.pk).update(status=Video.Status.READY)
    mock_enqueue.assert_not_called()


@pytest.mark.django_db
def test_processing_is_not_queued_before_commit(make_video, mock_enqueue, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        make_video()
    assert len(callbacks) == 1
    mock_enqueue.assert_not_called()
