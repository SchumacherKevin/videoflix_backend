"""Admin configuration of the video_app."""

from django.contrib import admin

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin view to maintain the video categories."""

    list_display = ('name',)
    search_fields = ('name',)
