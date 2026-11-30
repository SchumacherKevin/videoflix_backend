"""Database models of the video_app."""

from django.db import models


class Category(models.Model):
    """Genre used to group videos on the dashboard."""

    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        """Return the category name."""
        return self.name


class Video(models.Model):
    """Uploaded video that is converted to HLS in the background."""

    class Status(models.TextChoices):
        """Processing state of the HLS conversion."""

        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        READY = 'ready', 'Ready'
        FAILED = 'failed', 'Failed'

    title = models.CharField(max_length=120)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='videos')
    video_file = models.FileField(upload_to='videos/originals/')
    thumbnail = models.ImageField(upload_to='videos/thumbnails/', blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        """Return the video title."""
        return self.title
