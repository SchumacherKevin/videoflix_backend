"""Building and sending the transactional emails of the auth_app."""

from email.mime.image import MIMEImage
from pathlib import Path

LOGO_PATH = Path(__file__).resolve().parent / 'assets' / 'logo.png'
LOGO_CID = 'logo'


def attach_inline_logo(message):
    """Embed the Videoflix logo so HTML templates can use ``cid:logo``."""
    logo = MIMEImage(LOGO_PATH.read_bytes(), _subtype='png')
    logo.add_header('Content-ID', f'<{LOGO_CID}>')
    logo.add_header('Content-Disposition', 'inline', filename='logo.png')
    message.mixed_subtype = 'related'
    message.attach(logo)
    return message
