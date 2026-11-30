"""Background jobs (Django RQ) of the video pipeline."""

import logging

from .models import Video
from .utils import (
    RESOLUTIONS,
    build_hls_command,
    create_thumbnail_file,
    get_resolution_dir,
    get_thumbnail_name,
    get_thumbnail_path,
    run_ffmpeg,
)

logger = logging.getLogger(__name__)


def generate_thumbnail(video_id):
    """Create a JPEG thumbnail from the uploaded video and store it on the video."""
    video = Video.objects.get(pk=video_id)
    create_thumbnail_file(video.video_file.path, get_thumbnail_path(video_id))
    Video.objects.filter(pk=video_id).update(thumbnail=get_thumbnail_name(video_id))
    logger.info('Thumbnail created for video %s', video_id)


def convert_to_hls(video_id, resolution):
    """Convert the uploaded video into the HLS rendition of one resolution."""
    video = Video.objects.get(pk=video_id)
    output_dir = get_resolution_dir(video_id, resolution)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(build_hls_command(video.video_file.path, output_dir, RESOLUTIONS[resolution]))
    logger.info('HLS %s created for video %s', resolution, video_id)
