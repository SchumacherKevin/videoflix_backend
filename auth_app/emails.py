"""Building and sending the transactional emails of the auth_app."""

from email.mime.image import MIMEImage
from functools import partial
from pathlib import Path

import django_rq
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.template.loader import render_to_string

from .utils import ACTIVATION_PAGE, PASSWORD_RESET_PAGE, build_frontend_link, encode_uid

LOGO_PATH = Path(__file__).resolve().parent / 'assets' / 'logo.png'
LOGO_CID = 'logo'
TEMPLATE_DIR = 'auth_app/emails'


def attach_inline_logo(message):
    """Embed the Videoflix logo so HTML templates can use ``cid:logo``."""
    logo = MIMEImage(LOGO_PATH.read_bytes(), _subtype='png')
    logo.add_header('Content-ID', f'<{LOGO_CID}>')
    logo.add_header('Content-Disposition', 'inline', filename='logo.png')
    message.mixed_subtype = 'related'
    message.attach(logo)
    return message


def build_email(subject, template_name, context, recipient):
    """Render the text and HTML template into an email with inline logo."""
    text_body = render_to_string(f'{TEMPLATE_DIR}/{template_name}.txt', context)
    html_body = render_to_string(f'{TEMPLATE_DIR}/{template_name}.html', context)
    message = EmailMultiAlternatives(subject, text_body, settings.DEFAULT_FROM_EMAIL, [recipient])
    message.attach_alternative(html_body, 'text/html')
    return attach_inline_logo(message)


def get_user_name(user):
    """Return the local part of the email address as display name."""
    return user.email.split('@')[0]


def load_user(user_id):
    """Return the user with the given id, or None if it no longer exists."""
    return get_user_model().objects.filter(pk=user_id).first()


def send_activation_email(user_id, uidb64, token):
    """Send the account activation email to the given user (RQ job)."""
    user = load_user(user_id)
    if user is None:
        return
    context = {
        'user_name': get_user_name(user),
        'activation_link': build_frontend_link(ACTIVATION_PAGE, uidb64, token),
    }
    build_email('Confirm your email', 'activation', context, user.email).send()


def enqueue_activation_email(user_id, uidb64, token):
    """Queue the activation email once the current transaction is committed."""
    job = partial(django_rq.enqueue, send_activation_email, user_id, uidb64, token)
    transaction.on_commit(job)


def send_password_reset_email(user_id, uidb64, token):
    """Send the password reset email to the given user (RQ job)."""
    user = load_user(user_id)
    if user is None:
        return
    context = {
        'user_name': get_user_name(user),
        'reset_link': build_frontend_link(PASSWORD_RESET_PAGE, uidb64, token),
    }
    build_email('Reset your Password', 'password_reset', context, user.email).send()


def enqueue_password_reset_email(user_id, uidb64, token):
    """Queue the password reset email once the current transaction is committed."""
    job = partial(django_rq.enqueue, send_password_reset_email, user_id, uidb64, token)
    transaction.on_commit(job)


def request_password_reset(email):
    """Queue a reset email if an active user owns the address.

    Returns whether an email was queued; callers must not reveal this.
    """
    user = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        return False
    token = default_token_generator.make_token(user)
    enqueue_password_reset_email(user.pk, encode_uid(user), token)
    return True
