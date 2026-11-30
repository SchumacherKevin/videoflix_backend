"""Model signals that keep the video files and processing in sync."""

from functools import partial

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Video
from .tasks import enqueue_video_processing
from .utils import delete_video_files


@receiver(post_save, sender=Video)
def queue_processing_on_upload(sender, instance, created, **kwargs):
    """Start the HLS conversion when a new video was uploaded."""
    if created:
        enqueue_video_processing(instance.pk)


@receiver(post_delete, sender=Video)
def remove_files_on_delete(sender, instance, **kwargs):
    """Delete original, thumbnail and HLS files once the deletion is committed."""
    file_names = [instance.video_file.name, instance.thumbnail.name]
    transaction.on_commit(partial(delete_video_files, instance.pk, file_names))
