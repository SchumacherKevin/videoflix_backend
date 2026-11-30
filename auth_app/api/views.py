"""API views for the authentication endpoints."""

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.emails import enqueue_activation_email, request_password_reset
from auth_app.tokens import account_activation_token
from auth_app.utils import (
    activate_user,
    blacklist_refresh_token,
    decode_uid_to_user,
    delete_auth_cookies,
    encode_uid,
    get_access_token_from_refresh,
    get_user_for_reset_link,
    reset_user_password,
    set_access_cookie,
    set_auth_cookies,
)

from .serializers import (
    GENERIC_ERROR,
    LoginSerializer,
    PasswordConfirmSerializer,
    PasswordResetSerializer,
    RegistrationSerializer,
)

REFRESH_TOKEN_MISSING = {'detail': 'Refresh token missing.'}
PASSWORD_RESET_MESSAGE = 'An email has been sent to reset your password.'
INVALID_RESET_LINK = {'detail': 'Invalid or expired reset link.'}
LOGOUT_MESSAGE = 'Logout successful! All tokens will be deleted. Refresh token is now invalid.'


class RegisterView(APIView):
    """Register a new, inactive user and send the activation email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Create the user and return its data together with the token."""
        serializer = RegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        token = account_activation_token.make_token(user)
        enqueue_activation_email(user.pk, encode_uid(user), token)
        user_data = {'id': user.id, 'email': user.email}
        return Response({'user': user_data, 'token': token}, status=status.HTTP_201_CREATED)


class ActivateView(APIView):
    """Activate an account with the uid and token from the activation email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        """Activate the user if the token is valid, otherwise return 400."""
        user = decode_uid_to_user(uidb64)
        if user is None or not account_activation_token.check_token(user, token):
            return Response({'message': 'Activation failed.'}, status=status.HTTP_400_BAD_REQUEST)
        activate_user(user)
        return Response({'message': 'Account successfully activated.'}, status=status.HTTP_200_OK)


class LoginView(APIView):
    """Log a user in and store the JWT tokens in HttpOnly cookies."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Validate the credentials and set the access and refresh cookies."""
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response({'detail': GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.validated_data['user']
        user_data = {'id': user.id, 'username': user.email}
        response = Response({'detail': 'Login successful', 'user': user_data}, status=status.HTTP_200_OK)
        set_auth_cookies(response, RefreshToken.for_user(user))
        return response


class CookieTokenRefreshView(APIView):
    """Issue a new access token cookie from the refresh token cookie."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Refresh the access token; 400 without cookie, 401 if invalid."""
        raw_refresh_token = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        if raw_refresh_token is None:
            return Response(REFRESH_TOKEN_MISSING, status=status.HTTP_400_BAD_REQUEST)
        access_token = get_access_token_from_refresh(raw_refresh_token)
        if access_token is None:
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_401_UNAUTHORIZED)
        response = Response({'detail': 'Token refreshed', 'access': str(access_token)}, status=status.HTTP_200_OK)
        set_access_cookie(response, access_token)
        return response


class LogoutView(APIView):
    """Log the user out by blacklisting the refresh token and deleting cookies."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Invalidate the refresh token and remove both JWT cookies."""
        raw_refresh_token = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        if raw_refresh_token is None:
            return Response(REFRESH_TOKEN_MISSING, status=status.HTTP_400_BAD_REQUEST)
        blacklist_refresh_token(raw_refresh_token)
        response = Response({'detail': LOGOUT_MESSAGE}, status=status.HTTP_200_OK)
        delete_auth_cookies(response)
        return response


class PasswordResetView(APIView):
    """Request a password reset email without revealing whether the account exists."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        """Queue the reset email for active users and always answer the same way."""
        serializer = PasswordResetSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'detail': GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)
        request_password_reset(serializer.validated_data['email'])
        return Response({'detail': PASSWORD_RESET_MESSAGE}, status=status.HTTP_200_OK)


class PasswordConfirmView(APIView):
    """Set a new password with the uid and token from the reset email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, uidb64, token):
        """Validate the reset link and the new password, then store it."""
        user = get_user_for_reset_link(uidb64, token)
        if user is None:
            return Response(INVALID_RESET_LINK, status=status.HTTP_400_BAD_REQUEST)
        serializer = PasswordConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({'detail': GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)
        reset_user_password(user, serializer.validated_data['new_password'])
        return Response({'detail': 'Your Password has been successfully reset.'}, status=status.HTTP_200_OK)
