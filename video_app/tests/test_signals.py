"""Tests for the video_app signal handlers."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from video_app.models import Video
from video_app.signals import get_replaced_files
from video_app.tasks import PROCESSING_TIMEOUT, process_video
from video_app.utils import delete_video_files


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
    assert any(getattr(callback, 'args', ())[:1] == (process_video,) for callback in callbacks)
    mock_enqueue.assert_not_called()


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


@pytest.mark.django_db
def test_replacing_file_removes_old_files_and_reprocesses(
        make_video, media_root, mock_enqueue, django_capture_on_commit_callbacks):
    video = make_video()
    hls_dir, thumbnail = create_processed_files(video, media_root)
    old_original = media_root / video.video_file.name
    video = Video.objects.get(pk=video.pk)
    with django_capture_on_commit_callbacks(execute=True):
        video.video_file = SimpleUploadedFile('new.mp4', b'new', content_type='video/mp4')
        video.save()
    video.refresh_from_db()
    assert not old_original.exists() and not thumbnail.exists() and not hls_dir.exists()
    assert (media_root / video.video_file.name).read_bytes() == b'new'
    assert video.status == Video.Status.PENDING and not video.thumbnail
    mock_enqueue.assert_called_once_with(process_video, video.pk, job_timeout=PROCESSING_TIMEOUT)


@pytest.mark.django_db
def test_changing_title_keeps_processed_files(make_video, media_root, mock_enqueue, django_capture_on_commit_callbacks):
    video = make_video()
    hls_dir, thumbnail = create_processed_files(video, media_root)
    video = Video.objects.get(pk=video.pk)
    with django_capture_on_commit_callbacks(execute=True):
        video.title = 'Renamed'
        video.save()
    assert hls_dir.exists() and thumbnail.exists()
    mock_enqueue.assert_not_called()


def test_get_replaced_files_ignores_unsaved_video():
    assert get_replaced_files(Video(title='New')) is None


@pytest.mark.django_db
def test_get_replaced_files_ignores_unchanged_file(make_video):
    assert get_replaced_files(Video.objects.get(pk=make_video().pk)) is None


@pytest.mark.django_db
def test_get_replaced_files_returns_old_file_names(make_video):
    video = make_video()
    old_name = video.video_file.name
    video.video_file = SimpleUploadedFile('new.mp4', b'new')
    assert get_replaced_files(video) == [old_name, '']


@pytest.mark.django_db
def test_files_survive_when_deletion_is_not_committed(make_video, media_root, django_capture_on_commit_callbacks):
    video = make_video()
    original = media_root / video.video_file.name
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        video.delete()
    assert any(getattr(callback, 'func', None) is delete_video_files for callback in callbacks)
    assert original.exists()
