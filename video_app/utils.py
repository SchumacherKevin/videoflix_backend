"""Helper functions for the HLS video pipeline."""

import re
import shutil
import subprocess
import time
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.http import Http404

RESOLUTIONS = {'480p': 480, '720p': 720, '1080p': 1080}
PLAYLIST_NAME = 'index.m3u8'
SEGMENT_PATTERN = '%03d.ts'
SEGMENT_NAME_REGEX = re.compile(r'^\d{3,}\.ts$')
HLS_ENCODING_OPTIONS = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-c:a', 'aac', '-b:a', '128k']
SEGMENT_SECONDS = 6
# Keyframes at every segment boundary, otherwise HLS can only cut every ~10 s.
HLS_OUTPUT_OPTIONS = [
    '-force_key_frames', f'expr:gte(t,n_forced*{SEGMENT_SECONDS})',
    '-hls_time', str(SEGMENT_SECONDS),
    '-hls_playlist_type', 'vod',
]
THUMBNAIL_DIR = 'videos/thumbnails'
VIDEO_LIST_CACHE_PREFIX = 'video_list'
VIDEO_LIST_VERSION_KEY = 'video_list_version'
VIDEO_LIST_CACHE_TIMEOUT = 900
THUMBNAIL_OPTIONS = ['-frames:v', '1', '-vf', 'scale=640:-2']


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


def build_hls_command(source_path, output_dir, height):
    """Return the FFmpeg command that converts a video into one HLS rendition."""
    output_dir = Path(output_dir)
    return [
        'ffmpeg', '-y', '-i', str(source_path),
        '-vf', f'scale=-2:{height}',
        *HLS_ENCODING_OPTIONS,
        *HLS_OUTPUT_OPTIONS,
        '-hls_segment_filename', str(output_dir / SEGMENT_PATTERN),
        str(output_dir / PLAYLIST_NAME),
    ]


def build_thumbnail_command(source_path, thumbnail_path, seek_seconds=1):
    """Return the FFmpeg command that grabs one frame as JPEG thumbnail."""
    return [
        'ffmpeg', '-y', '-ss', str(seek_seconds), '-i', str(source_path),
        *THUMBNAIL_OPTIONS,
        str(thumbnail_path),
    ]


def get_thumbnail_name(video_id):
    """Return the storage name of a video thumbnail relative to MEDIA_ROOT."""
    return f'{THUMBNAIL_DIR}/{video_id}.jpg'


def get_thumbnail_path(video_id):
    """Return the absolute file path of a video thumbnail."""
    return Path(settings.MEDIA_ROOT) / get_thumbnail_name(video_id)


def run_ffmpeg(command):
    """Run an FFmpeg command and raise CalledProcessError on failure."""
    subprocess.run(command, check=True, capture_output=True)


def create_thumbnail_file(source_path, thumbnail_path):
    """Grab a frame at 1 s, falling back to the first frame for very short videos."""
    Path(thumbnail_path).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(build_thumbnail_command(source_path, thumbnail_path))
    if not Path(thumbnail_path).exists():
        run_ffmpeg(build_thumbnail_command(source_path, thumbnail_path, seek_seconds=0))


def delete_stored_file(name):
    """Delete a file from the media storage if it exists."""
    if name and default_storage.exists(name):
        default_storage.delete(name)


def delete_video_files(video_id, file_names):
    """Remove the HLS renditions and the given stored files of a video."""
    shutil.rmtree(get_hls_dir(video_id), ignore_errors=True)
    for name in file_names:
        delete_stored_file(name)


def get_hls_file(video_id, resolution, filename):
    """Return an existing HLS file of a video, or raise Http404."""
    if resolution not in RESOLUTIONS:
        raise Http404('Unknown resolution.')
    path = get_segment_path(video_id, resolution, filename)
    if not path.is_file():
        raise Http404('File not found.')
    return path


def get_hls_segment(video_id, resolution, segment):
    """Return an existing HLS segment such as ``000.ts``, or raise Http404."""
    if not SEGMENT_NAME_REGEX.match(segment):
        raise Http404('Invalid segment name.')
    return get_hls_file(video_id, resolution, segment)


def get_video_list_cache_key(host):
    """Return the cache key of the video list for a host and the current version.

    The host is part of the key because the thumbnail URLs are absolute. The
    version changes on every invalidation, which drops all hosts at once.
    """
    version = cache.get_or_set(VIDEO_LIST_VERSION_KEY, time.time_ns, None)
    return f'{VIDEO_LIST_CACHE_PREFIX}:{version}:{host}'


def invalidate_video_list_cache():
    """Make every cached video list stale by switching to a new version."""
    cache.set(VIDEO_LIST_VERSION_KEY, time.time_ns(), None)
