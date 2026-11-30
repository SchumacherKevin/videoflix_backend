"""API views for the authentication endpoints."""

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from auth_app.emails import enqueue_activation_email
from auth_app.tokens import account_activation_token
from auth_app.utils import activate_user, decode_uid_to_user, encode_uid, set_auth_cookies

from .serializers import GENERIC_ERROR, LoginSerializer, RegistrationSerializer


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
