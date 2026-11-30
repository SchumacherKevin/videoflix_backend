"""Token generators used for account activation links."""

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.crypto import constant_time_compare
from django.utils.http import base36_to_int


class AccountActivationTokenGenerator(PasswordResetTokenGenerator):
    """One-time token for account activation with its own lifetime.

    The activation state is part of the hash, so a token becomes invalid as
    soon as the account is active. The lifetime is read from
    ``settings.ACTIVATION_TOKEN_TIMEOUT`` instead of ``PASSWORD_RESET_TIMEOUT``.
    """

    def _make_hash_value(self, user, timestamp):
        """Build the hash input from user id, activation state and timestamp."""
        return f'{user.pk}{user.is_active}{timestamp}'

    def check_token(self, user, token):
        """Return True if the token is authentic and not expired."""
        timestamp = self._parse_timestamp(token)
        if not user or timestamp is None:
            return False
        if not self._has_valid_signature(user, token, timestamp):
            return False
        return not self._is_expired(timestamp)

    def _parse_timestamp(self, token):
        """Extract the timestamp part of a token, or None if malformed."""
        try:
            timestamp_b36, _ = token.split('-')
            return base36_to_int(timestamp_b36)
        except (AttributeError, ValueError):
            return None

    def _has_valid_signature(self, user, token, timestamp):
        """Check the token against the current and fallback secrets."""
        secrets = [self.secret, *self.secret_fallbacks]
        return any(
            constant_time_compare(self._make_token_with_timestamp(user, timestamp, secret), token)
            for secret in secrets
        )

    def _is_expired(self, timestamp):
        """Return True if the token is older than the activation timeout."""
        age_in_seconds = self._num_seconds(self._now()) - timestamp
        return age_in_seconds > settings.ACTIVATION_TOKEN_TIMEOUT


account_activation_token = AccountActivationTokenGenerator()
