"""Tests for the cookie based JWT authentication."""

import pytest
from django.conf import settings
from rest_framework.test import APIRequestFactory
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from auth_app.authentication import CookieJWTAuthentication


def request_with_access_cookie(value=None):
    """Build a GET request, optionally carrying an access token cookie."""
    factory = APIRequestFactory()
    if value is not None:
        factory.cookies[settings.ACCESS_TOKEN_COOKIE_NAME] = str(value)
    return factory.get('/api/video/')


def test_request_without_cookie_is_anonymous():
    assert CookieJWTAuthentication().authenticate(request_with_access_cookie()) is None


@pytest.mark.django_db
def test_valid_access_cookie_authenticates_user(user):
    token = AccessToken.for_user(user)
    authenticated_user, validated_token = CookieJWTAuthentication().authenticate(request_with_access_cookie(token))
    assert authenticated_user == user
    assert validated_token['user_id'] == str(user.pk)


def test_invalid_access_cookie_is_rejected():
    with pytest.raises(InvalidToken):
        CookieJWTAuthentication().authenticate(request_with_access_cookie('not-a-token'))


@pytest.mark.django_db
def test_refresh_token_is_not_accepted_as_access_token(user):
    with pytest.raises(InvalidToken):
        CookieJWTAuthentication().authenticate(request_with_access_cookie(RefreshToken.for_user(user)))
