"""Background jobs (Django RQ) of the video pipeline."""

import logging

from .models import Video
from .utils import create_thumbnail_file, get_thumbnail_name, get_thumbnail_path

logger = logging.getLogger(__name__)


def generate_thumbnail(video_id):
    """Create a JPEG thumbnail from the uploaded video and store it on the video."""
    video = Video.objects.get(pk=video_id)
    create_thumbnail_file(video.video_file.path, get_thumbnail_path(video_id))
    Video.objects.filter(pk=video_id).update(thumbnail=get_thumbnail_name(video_id))
    logger.info('Thumbnail created for video %s', video_id)
