"""Tests for the background jobs of the video pipeline."""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from video_app.models import Video
from video_app.tasks import generate_thumbnail

RUN_PATH = 'video_app.utils.subprocess.run'
requires_ffmpeg = pytest.mark.skipif(shutil.which('ffmpeg') is None, reason='ffmpeg not installed')


def fake_ffmpeg(output_on_calls=(1,)):
    """Return a subprocess.run replacement that writes the output file on the given call numbers."""
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if len(calls) in output_on_calls:
            Path(command[-1]).write_bytes(b'jpg')
    return run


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
def test_generate_thumbnail_with_real_ffmpeg(make_video, media_root, tmp_path):
    clip = tmp_path / 'clip.mp4'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc=duration=2:size=320x240',
                    '-pix_fmt', 'yuv420p', str(clip)], check=True)
    video = make_video()
    shutil.copy(clip, video.video_file.path)
    generate_thumbnail(video.pk)
    assert (media_root / f'videos/thumbnails/{video.pk}.jpg').stat().st_size > 0
