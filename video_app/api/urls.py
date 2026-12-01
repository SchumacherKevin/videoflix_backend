"""URL routes for the video endpoints."""

from django.urls import path, re_path

from .views import HlsPlaylistView, HlsSegmentView, VideoListView

urlpatterns = [
    path('video/', VideoListView.as_view(), name='video_list'),
    path(
        'video/<int:movie_id>/<str:resolution>/index.m3u8',
        HlsPlaylistView.as_view(),
        name='hls_playlist',
    ),
    # Hls.js requests segments relative to the playlist, i.e. without trailing slash.
    re_path(
        r'^video/(?P<movie_id>\d+)/(?P<resolution>[^/]+)/(?P<segment>[^/]+\.ts)/?$',
        HlsSegmentView.as_view(),
        name='hls_segment',
    ),
]
