"""App configuration of the video_app."""

from django.apps import AppConfig


class VideoAppConfig(AppConfig):
    """Configure the video_app and register its signal handlers."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'video_app'

    def ready(self):
        """Import the signal handlers so they get connected."""
        from . import signals  # noqa: F401
