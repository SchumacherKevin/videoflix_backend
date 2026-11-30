"""Tests for the video_app helper functions."""

from video_app.utils import (
    RESOLUTIONS,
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
