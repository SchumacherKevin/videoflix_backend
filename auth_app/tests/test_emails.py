"""Tests for the email helpers of the auth_app."""

from django.core.mail import EmailMultiAlternatives

from auth_app.emails import LOGO_PATH, attach_inline_logo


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
