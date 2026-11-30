"""Helper functions for the HLS video pipeline."""

from pathlib import Path

from django.conf import settings

RESOLUTIONS = {'480p': 480, '720p': 720, '1080p': 1080}
PLAYLIST_NAME = 'index.m3u8'


def get_hls_dir(video_id):
    """Return the directory that holds all HLS renditions of a video."""
    return Path(settings.MEDIA_ROOT) / 'videos' / 'hls' / str(video_id)


def get_resolution_dir(video_id, resolution):
    """Return the directory of one HLS rendition, e.g. ``.../42/720p``."""
    return get_hls_dir(video_id) / resolution


def get_playlist_path(video_id, resolution):
    """Return the path of the HLS playlist of one rendition."""
    return get_resolution_dir(video_id, resolution) / PLAYLIST_NAME


def get_segment_path(video_id, resolution, segment):
    """Return the path of a single HLS segment of one rendition."""
    return get_resolution_dir(video_id, resolution) / segment
