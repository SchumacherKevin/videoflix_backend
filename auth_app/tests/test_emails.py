"""Tests for the email helpers of the auth_app."""

from unittest.mock import patch

import pytest
from django.core.mail import EmailMultiAlternatives

from auth_app.emails import (
    LOGO_PATH,
    attach_inline_logo,
    enqueue_password_reset_email,
    send_activation_email,
    send_password_reset_email,
)


def build_message():
    """Return a simple HTML email without attachments."""
    message = EmailMultiAlternatives('Subject', 'Text body', 'from@example.com', ['to@example.com'])
    message.attach_alternative('<img src="cid:logo">', 'text/html')
    return message


def test_logo_file_exists():
    assert LOGO_PATH.is_file()


def test_attach_inline_logo_embeds_logo_as_related_part():
    raw_message = attach_inline_logo(build_message()).message().as_string()
    assert 'multipart/related' in raw_message
    assert 'Content-ID: <logo>' in raw_message
    assert 'Content-Disposition: inline; filename="logo.png"' in raw_message


@pytest.mark.django_db
def test_send_activation_email_sends_mail_with_link(user, mailoutbox):
    send_activation_email(user.pk, 'MQ', 'abc-123')
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.subject == 'Confirm your email'
    assert mail.to == [user.email]
    assert 'activate.html?uid=MQ&token=abc-123' in mail.body
    assert 'activate.html?uid=MQ&amp;token=abc-123' in mail.alternatives[0][0]
    assert 'Content-ID: <logo>' in mail.message().as_string()


@pytest.mark.django_db
def test_send_activation_email_ignores_unknown_user(mailoutbox):
    send_activation_email(999, 'OTk5', 'abc-123')
    assert mailoutbox == []


@pytest.mark.django_db
def test_send_password_reset_email_sends_mail_with_link(user, mailoutbox):
    send_password_reset_email(user.pk, 'MQ', 'abc-123')
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.subject == 'Reset your Password'
    assert mail.to == [user.email]
    assert 'confirm_password.html?uid=MQ&token=abc-123' in mail.body
    assert 'confirm_password.html?uid=MQ&amp;token=abc-123' in mail.alternatives[0][0]
    assert 'Content-ID: <logo>' in mail.message().as_string()


@pytest.mark.django_db
def test_send_password_reset_email_ignores_unknown_user(mailoutbox):
    send_password_reset_email(999, 'OTk5', 'abc-123')
    assert mailoutbox == []


@pytest.mark.django_db
def test_enqueue_password_reset_email_queues_job_after_commit(django_capture_on_commit_callbacks):
    with patch('auth_app.emails.django_rq.enqueue') as enqueue:
        with django_capture_on_commit_callbacks(execute=True):
            enqueue_password_reset_email(1, 'MQ', 'abc-123')
    enqueue.assert_called_once_with(send_password_reset_email, 1, 'MQ', 'abc-123')
