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


def create_processed_files(video, media_root):
    """Simulate a processed video: thumbnail and HLS files on disk."""
    hls_dir = media_root / 'videos' / 'hls' / str(video.pk) / '480p'
    hls_dir.mkdir(parents=True)
    (hls_dir / 'index.m3u8').write_text('#EXTM3U')
    thumbnail = media_root / 'videos' / 'thumbnails' / f'{video.pk}.jpg'
    thumbnail.parent.mkdir(parents=True)
    thumbnail.write_bytes(b'jpg')
    Video.objects.filter(pk=video.pk).update(thumbnail=f'videos/thumbnails/{video.pk}.jpg')
    return hls_dir.parent, thumbnail


@pytest.mark.django_db
def test_deleting_video_removes_all_files(make_video, media_root, django_capture_on_commit_callbacks):
    video = make_video()
    hls_dir, thumbnail = create_processed_files(video, media_root)
    original = media_root / video.video_file.name
    with django_capture_on_commit_callbacks(execute=True):
        Video.objects.get(pk=video.pk).delete()
    assert not original.exists()
    assert not thumbnail.exists()
    assert not hls_dir.exists()


@pytest.mark.django_db
def test_deleting_video_without_processed_files_works(make_video, django_capture_on_commit_callbacks):
    video = make_video()
    with django_capture_on_commit_callbacks(execute=True):
        video.delete()
    assert not Video.objects.exists()
