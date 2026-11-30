"""Serializers for the authentication endpoints."""

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

GENERIC_ERROR = 'Please check your input and try again.'
GENERIC_FIELD_ERRORS = {
    'required': GENERIC_ERROR,
    'blank': GENERIC_ERROR,
    'invalid': GENERIC_ERROR,
    'null': GENERIC_ERROR,
}


def generic_field(field_class, **kwargs):
    """Create a serializer field that only reports the generic error."""
    return field_class(error_messages=GENERIC_FIELD_ERRORS, **kwargs)


def validate_matching_passwords(password, confirmation):
    """Raise the generic error unless both passwords match and are valid."""
    if password != confirmation:
        raise serializers.ValidationError(GENERIC_ERROR)
    try:
        validate_password(password)
    except DjangoValidationError:
        raise serializers.ValidationError(GENERIC_ERROR)


class RegistrationSerializer(serializers.Serializer):
    """Validate registration data and create an inactive user."""

    email = generic_field(serializers.EmailField)
    password = generic_field(serializers.CharField, write_only=True)
    confirmed_password = generic_field(serializers.CharField, write_only=True)

    def validate_email(self, value):
        """Normalize the email and reject addresses that are already in use."""
        email = value.strip().lower()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(GENERIC_ERROR)
        return email

    def validate(self, attrs):
        """Ensure both passwords match and satisfy the password rules."""
        validate_matching_passwords(attrs['password'], attrs['confirmed_password'])
        return attrs

    def create(self, validated_data):
        """Create the user inactive until the email address is confirmed."""
        email = validated_data['email']
        return get_user_model().objects.create_user(
            username=email,
            email=email,
            password=validated_data['password'],
            is_active=False,
        )


class LoginSerializer(serializers.Serializer):
    """Validate login credentials of an active user."""

    email = generic_field(serializers.EmailField)
    password = generic_field(serializers.CharField, write_only=True)

    def validate(self, attrs):
        """Authenticate the user; inactive or unknown users get the generic error."""
        user = authenticate(
            request=self.context.get('request'),
            username=attrs['email'].strip().lower(),
            password=attrs['password'],
        )
        if user is None:
            raise serializers.ValidationError(GENERIC_ERROR)
        attrs['user'] = user
        return attrs


class PasswordResetSerializer(serializers.Serializer):
    """Validate the email address of a password reset request."""

    email = generic_field(serializers.EmailField)

    def validate_email(self, value):
        """Normalize the email address."""
        return value.strip().lower()


class PasswordConfirmSerializer(serializers.Serializer):
    """Validate the new password of a password reset."""

    new_password = generic_field(serializers.CharField, write_only=True)
    confirm_password = generic_field(serializers.CharField, write_only=True)

    def validate(self, attrs):
        """Ensure both passwords match and satisfy the password rules."""
        validate_matching_passwords(attrs['new_password'], attrs['confirm_password'])
        return attrs
