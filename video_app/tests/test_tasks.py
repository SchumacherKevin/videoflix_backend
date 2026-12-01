"""Tests for the background jobs of the video pipeline."""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from video_app.models import Video
from video_app.tasks import convert_to_hls, generate_thumbnail, process_video
from video_app.utils import run_ffmpeg

RUN_PATH = 'video_app.utils.subprocess.run'
requires_ffmpeg = pytest.mark.skipif(shutil.which('ffmpeg') is None, reason='ffmpeg not installed')


def fake_ffmpeg(output_on_calls=(1,)):
    """Return a subprocess.run replacement that writes the output file on the given call numbers."""
    calls = []

    def run(command, **kwargs):
        """Record the call and create the output file when requested."""
        calls.append(command)
        if len(calls) in output_on_calls:
            Path(command[-1]).write_bytes(b'jpg')
    return run


def record_status_during(video_id, statuses):
    """Return a step replacement that records the video status while it runs."""
    def step(*args):
        """Remember the status the video has while this step runs."""
        statuses.append(Video.objects.get(pk=video_id).status)
    return step


@pytest.fixture
def real_video(make_video, tmp_path):
    """Return a saved video whose file is a real 3 second clip with audio."""
    clip = tmp_path / 'clip.mp4'
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc=duration=3:size=640x360',
        '-f', 'lavfi', '-i', 'sine=duration=3', '-shortest', '-pix_fmt', 'yuv420p', str(clip),
    ], check=True)
    video = make_video()
    shutil.copy(clip, video.video_file.path)
    return video


@pytest.mark.django_db
def test_generate_thumbnail_sets_thumbnail_field(make_video, media_root):
    video = make_video()
    with patch(RUN_PATH, side_effect=fake_ffmpeg()) as run:
        generate_thumbnail(video.pk)
    video.refresh_from_db()
    assert video.thumbnail.name == f'videos/thumbnails/{video.pk}.jpg'
    assert (media_root / video.thumbnail.name).is_file()
    assert run.call_count == 1


@pytest.mark.django_db
def test_generate_thumbnail_retries_at_first_frame(make_video):
    video = make_video()
    with patch(RUN_PATH, side_effect=fake_ffmpeg(output_on_calls=(2,))) as run:
        generate_thumbnail(video.pk)
    assert run.call_count == 2
    first_seek, second_seek = (call.args[0][3] for call in run.call_args_list)
    assert (first_seek, second_seek) == ('1', '0')


@pytest.mark.django_db
def test_generate_thumbnail_raises_when_ffmpeg_fails(make_video):
    video = make_video()
    with patch(RUN_PATH, side_effect=subprocess.CalledProcessError(1, 'ffmpeg')):
        with pytest.raises(subprocess.CalledProcessError):
            generate_thumbnail(video.pk)
    assert not Video.objects.get(pk=video.pk).thumbnail


@requires_ffmpeg
@pytest.mark.django_db
def test_generate_thumbnail_with_real_ffmpeg(real_video, media_root):
    generate_thumbnail(real_video.pk)
    assert (media_root / f'videos/thumbnails/{real_video.pk}.jpg').stat().st_size > 0


@pytest.mark.django_db
def test_convert_to_hls_runs_ffmpeg_into_resolution_dir(make_video, media_root):
    video = make_video()
    with patch(RUN_PATH) as run:
        convert_to_hls(video.pk, '720p')
    output_dir = media_root / 'videos' / 'hls' / str(video.pk) / '720p'
    command = run.call_args.args[0]
    assert output_dir.is_dir()
    assert 'scale=-2:720' in command
    assert command[-1] == str(output_dir / 'index.m3u8')


@pytest.mark.django_db
def test_convert_to_hls_rejects_unknown_resolution(make_video):
    with patch(RUN_PATH), pytest.raises(KeyError):
        convert_to_hls(make_video().pk, '4k')


@requires_ffmpeg
@pytest.mark.django_db
def test_convert_to_hls_with_real_ffmpeg(real_video, media_root):
    convert_to_hls(real_video.pk, '480p')
    output_dir = media_root / 'videos' / 'hls' / str(real_video.pk) / '480p'
    assert (output_dir / 'index.m3u8').is_file()
    assert (output_dir / '000.ts').is_file()


@pytest.mark.django_db
def test_process_video_runs_all_steps_and_marks_ready(make_video):
    video, statuses = make_video(), []
    with patch('video_app.tasks.generate_thumbnail', side_effect=record_status_during(video.pk, statuses)), \
            patch('video_app.tasks.convert_to_hls') as convert:
        process_video(video.pk)
    assert statuses == [Video.Status.PROCESSING]
    assert [call.args[1] for call in convert.call_args_list] == ['480p', '720p', '1080p']
    assert Video.objects.get(pk=video.pk).status == Video.Status.READY


@pytest.mark.django_db
def test_process_video_marks_failed_and_reraises(make_video):
    video = make_video()
    with patch('video_app.tasks.generate_thumbnail'), \
            patch('video_app.tasks.convert_to_hls', side_effect=subprocess.CalledProcessError(1, 'ffmpeg')):
        with pytest.raises(subprocess.CalledProcessError):
            process_video(video.pk)
    assert Video.objects.get(pk=video.pk).status == Video.Status.FAILED


@pytest.mark.django_db
def test_process_video_ignores_deleted_video():
    process_video(999)
    assert not Video.objects.filter(pk=999).exists()


@requires_ffmpeg
@pytest.mark.django_db
def test_process_video_with_real_ffmpeg(real_video, media_root):
    process_video(real_video.pk)
    real_video.refresh_from_db()
    assert real_video.status == Video.Status.READY
    assert real_video.thumbnail.name == f'videos/thumbnails/{real_video.pk}.jpg'
    for resolution in ('480p', '720p', '1080p'):
        assert (media_root / 'videos' / 'hls' / str(real_video.pk) / resolution / 'index.m3u8').is_file()


def test_run_ffmpeg_checks_exit_code_and_captures_output():
    with patch(RUN_PATH) as run:
        run_ffmpeg(['ffmpeg', '-version'])
    run.assert_called_once_with(['ffmpeg', '-version'], check=True, capture_output=True)
