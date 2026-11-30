"""URL routes for the authentication endpoints."""

from django.urls import path

from .views import RegisterView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
]
