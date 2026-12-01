"""Tests for the video_app helper functions."""

import pytest
from django.http import Http404

from video_app.utils import (
    RESOLUTIONS,
    build_hls_command,
    build_thumbnail_command,
    delete_stored_file,
    get_hls_file,
    get_hls_segment,
    get_hls_dir,
    get_playlist_path,
    get_resolution_dir,
    get_segment_path,
)


def test_resolutions_cover_480p_720p_and_1080p():
    assert RESOLUTIONS == {'480p': 480, '720p': 720, '1080p': 1080}


def test_hls_dir_lives_in_media_root(media_root):
    assert get_hls_dir(42) == media_root / 'videos' / 'hls' / '42'


def test_resolution_dir_is_below_hls_dir(media_root):
    assert get_resolution_dir(42, '720p') == media_root / 'videos' / 'hls' / '42' / '720p'


def test_playlist_and_segment_paths(media_root):
    resolution_dir = media_root / 'videos' / 'hls' / '42' / '480p'
    assert get_playlist_path(42, '480p') == resolution_dir / 'index.m3u8'
    assert get_segment_path(42, '480p', '000.ts') == resolution_dir / '000.ts'


def test_build_hls_command_scales_and_writes_playlist(tmp_path):
    command = build_hls_command('in.mp4', tmp_path, 720)
    assert command[:4] == ['ffmpeg', '-y', '-i', 'in.mp4']
    assert command[command.index('-vf') + 1] == 'scale=-2:720'
    assert command[command.index('-hls_segment_filename') + 1] == str(tmp_path / '%03d.ts')
    assert command[-1] == str(tmp_path / 'index.m3u8')
    assert '-hls_playlist_type' in command and 'vod' in command


def test_build_thumbnail_command_grabs_single_frame():
    command = build_thumbnail_command('in.mp4', 'thumb.jpg')
    assert command[:6] == ['ffmpeg', '-y', '-ss', '1', '-i', 'in.mp4']
    assert command[command.index('-frames:v') + 1] == '1'
    assert command[-1] == 'thumb.jpg'


def test_build_thumbnail_command_accepts_custom_seek():
    assert build_thumbnail_command('in.mp4', 'thumb.jpg', seek_seconds=0)[3] == '0'


def test_build_hls_command_forces_keyframes_at_segment_boundaries(tmp_path):
    command = build_hls_command('in.mp4', tmp_path, 480)
    assert command[command.index('-force_key_frames') + 1] == 'expr:gte(t,n_forced*6)'
    assert command[command.index('-hls_time') + 1] == '6'


def test_delete_stored_file_removes_existing_file(media_root):
    stored = media_root / 'videos' / 'originals' / 'clip.mp4'
    stored.parent.mkdir(parents=True)
    stored.write_bytes(b'data')
    delete_stored_file('videos/originals/clip.mp4')
    assert not stored.exists()


def test_delete_stored_file_ignores_missing_or_empty_names():
    delete_stored_file('videos/originals/missing.mp4')
    delete_stored_file('')


def test_get_hls_file_returns_existing_file(media_root):
    playlist = media_root / 'videos' / 'hls' / '1' / '480p' / 'index.m3u8'
    playlist.parent.mkdir(parents=True)
    playlist.write_text('#EXTM3U')
    assert get_hls_file(1, '480p', 'index.m3u8') == playlist


@pytest.mark.parametrize('resolution, filename', [('4k', 'index.m3u8'), ('480p', 'index.m3u8')])
def test_get_hls_file_raises_404(resolution, filename):
    with pytest.raises(Http404):
        get_hls_file(1, resolution, filename)


@pytest.mark.parametrize('segment', ['../index.m3u8', '000.mp4', 'a.ts'])
def test_get_hls_segment_rejects_invalid_names(segment):
    with pytest.raises(Http404):
        get_hls_segment(1, '480p', segment)
