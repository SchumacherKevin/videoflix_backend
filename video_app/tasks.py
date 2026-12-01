"""Background jobs (Django RQ) of the video pipeline."""

import logging
from functools import partial

import django_rq
from django.db import transaction

from .models import Video
from .utils import (
    RESOLUTIONS,
    build_hls_command,
    create_thumbnail_file,
    get_resolution_dir,
    get_thumbnail_name,
    get_thumbnail_path,
    invalidate_video_list_cache,
    run_ffmpeg,
)

logger = logging.getLogger(__name__)

# Converting long videos to three resolutions can exceed the RQ default of 900 s.
PROCESSING_TIMEOUT = 3600


def update_video(video_id, **fields):
    """Update fields without model signals and refresh the cached video list."""
    Video.objects.filter(pk=video_id).update(**fields)
    invalidate_video_list_cache()


def generate_thumbnail(video_id):
    """Create a JPEG thumbnail from the uploaded video and store it on the video."""
    video = Video.objects.get(pk=video_id)
    create_thumbnail_file(video.video_file.path, get_thumbnail_path(video_id))
    update_video(video_id, thumbnail=get_thumbnail_name(video_id))
    logger.info('Thumbnail created for video %s', video_id)


def convert_to_hls(video_id, resolution):
    """Convert the uploaded video into the HLS rendition of one resolution."""
    video = Video.objects.get(pk=video_id)
    output_dir = get_resolution_dir(video_id, resolution)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(build_hls_command(video.video_file.path, output_dir, RESOLUTIONS[resolution]))
    logger.info('HLS %s created for video %s', resolution, video_id)


def set_video_status(video_id, status):
    """Store a new processing status without triggering model signals."""
    update_video(video_id, status=status)


def run_processing_steps(video_id):
    """Create the thumbnail and all HLS renditions of a video."""
    generate_thumbnail(video_id)
    for resolution in RESOLUTIONS:
        convert_to_hls(video_id, resolution)


def process_video(video_id):
    """RQ job: process an uploaded video and keep its status up to date."""
    set_video_status(video_id, Video.Status.PROCESSING)
    try:
        run_processing_steps(video_id)
    except Video.DoesNotExist:
        logger.warning('Video %s was deleted during processing', video_id)
        return
    except Exception:
        set_video_status(video_id, Video.Status.FAILED)
        logger.exception('Processing failed for video %s', video_id)
        raise
    set_video_status(video_id, Video.Status.READY)


def enqueue_video_processing(video_id):
    """Queue the processing job once the current transaction is committed."""
    job = partial(django_rq.enqueue, process_video, video_id, job_timeout=PROCESSING_TIMEOUT)
    transaction.on_commit(job)
