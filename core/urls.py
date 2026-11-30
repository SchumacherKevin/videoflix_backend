"""Root URL configuration of the Videoflix backend."""

from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

THUMBNAIL_ROOT = Path(settings.MEDIA_ROOT) / 'videos' / 'thumbnails'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('auth_app.api.urls')),
    path('api/', include('video_app.api.urls')),
    re_path(
        r'^media/videos/thumbnails/(?P<path>.+)$',
        serve,
        {'document_root': THUMBNAIL_ROOT},
    ),
]
