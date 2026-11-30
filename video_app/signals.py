"""Model signals that keep the video files and processing in sync."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Video
from .tasks import enqueue_video_processing


@receiver(post_save, sender=Video)
def queue_processing_on_upload(sender, instance, created, **kwargs):
    """Start the HLS conversion when a new video was uploaded."""
    if created:
        enqueue_video_processing(instance.pk)
