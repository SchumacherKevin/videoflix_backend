"""Admin configuration of the video_app."""

from django.contrib import admin

from .models import Category, Video


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin view to maintain the video categories."""

    list_display = ('name',)
    search_fields = ('name',)


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    """Admin view to upload videos and follow their HLS conversion."""

    list_display = ('title', 'category', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('title',)
    readonly_fields = ('thumbnail', 'status', 'created_at')
