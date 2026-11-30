"""Tests for the registration serializer."""

import pytest
from rest_framework.exceptions import ValidationError

from auth_app.api.serializers import GENERIC_ERROR, RegistrationSerializer, validate_matching_passwords
from conftest import TEST_EMAIL

VALID_PASSWORD = 'securepassword'


def registration_data(**overrides):
    """Return valid registration data, optionally overridden."""
    data = {
        'email': 'new@example.com',
        'password': VALID_PASSWORD,
        'confirmed_password': VALID_PASSWORD,
    }
    data.update(overrides)
    return data


def collect_messages(errors):
    """Flatten nested serializer errors into a set of message strings."""
    if isinstance(errors, dict):
        return set().union(*(collect_messages(value) for value in errors.values()))
    if isinstance(errors, list):
        return set().union(*(collect_messages(value) for value in errors))
    return {str(errors)}


def assert_only_generic_errors(data):
    """Assert the data is rejected with nothing but the generic message."""
    serializer = RegistrationSerializer(data=data)
    assert not serializer.is_valid()
    assert collect_messages(serializer.errors) == {GENERIC_ERROR}


@pytest.mark.django_db
def test_valid_data_creates_inactive_user():
    serializer = RegistrationSerializer(data=registration_data())
    assert serializer.is_valid()
    user = serializer.save()
    assert user.is_active is False
    assert user.username == user.email == 'new@example.com'
    assert user.check_password(VALID_PASSWORD)


@pytest.mark.django_db
def test_email_is_normalized():
    serializer = RegistrationSerializer(data=registration_data(email='  New@Example.COM '))
    assert serializer.is_valid()
    assert serializer.save().email == 'new@example.com'


@pytest.mark.django_db
def test_duplicate_email_is_rejected(user):
    assert_only_generic_errors(registration_data(email=TEST_EMAIL.upper()))


@pytest.mark.django_db
def test_duplicate_of_inactive_account_is_rejected(django_user_model):
    django_user_model.objects.create_user(
        username='new@example.com', email='new@example.com', password=VALID_PASSWORD, is_active=False,
    )
    assert_only_generic_errors(registration_data())


@pytest.mark.django_db
@pytest.mark.parametrize('overrides', [
    {'confirmed_password': 'otherpassword'},
    {'password': 'short', 'confirmed_password': 'short'},
    {'email': 'not-an-email'},
    {'email': ''},
])
def test_invalid_input_returns_generic_error(overrides):
    assert_only_generic_errors(registration_data(**overrides))


@pytest.mark.django_db
def test_missing_fields_return_generic_error():
    assert_only_generic_errors({})


@pytest.mark.parametrize('password, confirmation', [('securepassword', 'different1'), ('short', 'short')])
def test_validate_matching_passwords_rejects_invalid_pairs(password, confirmation):
    with pytest.raises(ValidationError):
        validate_matching_passwords(password, confirmation)


def test_validate_matching_passwords_accepts_valid_pair():
    validate_matching_passwords('securepassword', 'securepassword')
