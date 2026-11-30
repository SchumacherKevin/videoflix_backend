"""Tests for the email templates of the auth_app."""

from django.template.loader import render_to_string

ACTIVATION_CONTEXT = {
    'user_name': 'jane',
    'activation_link': 'http://127.0.0.1:5500/pages/auth/activate.html?uid=MQ&token=abc-123',
}


def test_activation_html_contains_logo_name_and_link():
    html = render_to_string('auth_app/emails/activation.html', ACTIVATION_CONTEXT)
    assert 'src="cid:logo"' in html
    assert 'jane' in html
    assert 'href="http://127.0.0.1:5500/pages/auth/activate.html?uid=MQ&amp;token=abc-123"' in html
    assert 'Activate account' in html


def test_activation_text_contains_plain_link():
    text = render_to_string('auth_app/emails/activation.txt', ACTIVATION_CONTEXT)
    assert ACTIVATION_CONTEXT['activation_link'] in text


RESET_CONTEXT = {
    'user_name': 'jane',
    'reset_link': 'http://127.0.0.1:5500/pages/auth/confirm_password.html?uid=MQ&token=abc-123',
}


def test_password_reset_html_contains_logo_and_link():
    html = render_to_string('auth_app/emails/password_reset.html', RESET_CONTEXT)
    assert 'src="cid:logo"' in html
    assert 'href="http://127.0.0.1:5500/pages/auth/confirm_password.html?uid=MQ&amp;token=abc-123"' in html
    assert 'Reset password' in html
    assert 'valid for 1 hour' in html


def test_password_reset_text_contains_plain_link():
    text = render_to_string('auth_app/emails/password_reset.txt', RESET_CONTEXT)
    assert RESET_CONTEXT['reset_link'] in text
