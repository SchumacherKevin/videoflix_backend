"""Model signals that keep the video files and processing in sync."""

from functools import partial

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Category, Video
from .tasks import enqueue_video_processing
from .utils import delete_video_files, invalidate_video_list_cache


def get_replaced_files(instance):
    """Return the stored file names if the video file is being replaced, else None."""
    if instance.pk is None:
        return None
    stored = Video.objects.filter(pk=instance.pk).values('video_file', 'thumbnail').first()
    if stored is None or stored['video_file'] == instance.video_file.name:
        return None
    return [stored['video_file'], stored['thumbnail']]


@receiver(pre_save, sender=Video)
def reset_replaced_video(sender, instance, **kwargs):
    """Remember old files and reset status and thumbnail when the file changes."""
    instance._replaced_files = get_replaced_files(instance)
    if instance._replaced_files:
        instance.status = Video.Status.PENDING
        instance.thumbnail = ''


@receiver(post_save, sender=Video)
def queue_processing_on_upload(sender, instance, created, **kwargs):
    """Start the HLS conversion for new videos and for replaced video files."""
    replaced_files = getattr(instance, '_replaced_files', None)
    if replaced_files:
        transaction.on_commit(partial(delete_video_files, instance.pk, replaced_files))
    if created or replaced_files:
        enqueue_video_processing(instance.pk)
    instance._replaced_files = None


@receiver(post_delete, sender=Video)
def remove_files_on_delete(sender, instance, **kwargs):
    """Delete original, thumbnail and HLS files once the deletion is committed."""
    file_names = [instance.video_file.name, instance.thumbnail.name]
    transaction.on_commit(partial(delete_video_files, instance.pk, file_names))


@receiver(post_save, sender=Video)
@receiver(post_delete, sender=Video)
@receiver(post_save, sender=Category)
@receiver(post_delete, sender=Category)
def invalidate_cache_on_change(sender, **kwargs):
    """Drop the cached video list once a video or category change is committed."""
    transaction.on_commit(invalidate_video_list_cache)
