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
