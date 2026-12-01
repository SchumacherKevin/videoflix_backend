"""API views for the video endpoints."""

from django.core.cache import cache
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from video_app.models import Video

from video_app.utils import (
    PLAYLIST_NAME,
    VIDEO_LIST_CACHE_TIMEOUT,
    get_hls_file,
    get_hls_segment,
    get_video_list_cache_key,
)

from .serializers import VideoListSerializer

PLAYLIST_CONTENT_TYPE = 'application/vnd.apple.mpegurl'
SEGMENT_CONTENT_TYPE = 'video/MP2T'


class VideoListView(generics.ListAPIView):
    """List all processed videos, newest first (JWT cookie required)."""

    serializer_class = VideoListSerializer
    pagination_class = None

    def get_queryset(self):
        """Return only videos whose HLS conversion has finished."""
        return Video.objects.filter(status=Video.Status.READY).select_related('category')

    def list(self, request, *args, **kwargs):
        """Return the video list from the cache, serializing it on a cache miss."""
        cache_key = get_video_list_cache_key(request.get_host())
        data = cache.get(cache_key)
        if data is None:
            data = self.get_serializer(self.get_queryset(), many=True).data
            cache.set(cache_key, data, VIDEO_LIST_CACHE_TIMEOUT)
        return Response(data)


class HlsPlaylistView(APIView):
    """Serve the HLS playlist of one resolution of a processed video."""

    def get(self, request, movie_id, resolution):
        """Return the index.m3u8 file or 404 if video or rendition is missing."""
        get_object_or_404(Video, pk=movie_id, status=Video.Status.READY)
        playlist = get_hls_file(movie_id, resolution, PLAYLIST_NAME)
        return FileResponse(playlist.open('rb'), content_type=PLAYLIST_CONTENT_TYPE)


class HlsSegmentView(APIView):
    """Serve a single HLS segment of one resolution of a processed video."""

    def get(self, request, movie_id, resolution, segment):
        """Return the .ts segment or 404 if video, rendition or segment is missing."""
        get_object_or_404(Video, pk=movie_id, status=Video.Status.READY)
        segment_path = get_hls_segment(movie_id, resolution, segment)
        return FileResponse(segment_path.open('rb'), content_type=SEGMENT_CONTENT_TYPE)
