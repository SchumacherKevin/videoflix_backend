"""API views for the video endpoints."""

from rest_framework import generics

from video_app.models import Video

from .serializers import VideoListSerializer


class VideoListView(generics.ListAPIView):
    """List all processed videos, newest first (JWT cookie required)."""

    serializer_class = VideoListSerializer
    pagination_class = None

    def get_queryset(self):
        """Return only videos whose HLS conversion has finished."""
        return Video.objects.filter(status=Video.Status.READY).select_related('category')
