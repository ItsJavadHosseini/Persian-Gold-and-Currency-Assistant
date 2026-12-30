"""Configuration for the Gmail integration."""

import os
from pathlib import Path


# Private configuration directory
CONFIG_DIR = Path(
    os.getenv(
        "PGCA_CONFIG_DIR",
        str(
            Path.home()
            / ".config"
            / "persian-gold-and-currency-assistant"
        ),
    )
).expanduser()


# Google OAuth client credentials
OAUTH_CLIENT_FILE = Path(
    os.getenv(
        "PGCA_GMAIL_OAUTH_CLIENT_FILE",
        str(CONFIG_DIR / "google-oauth-client.json"),
    )
).expanduser()


# User OAuth token storage
TOKEN_FILE = Path(
    os.getenv(
        "PGCA_GMAIL_TOKEN_FILE",
        str(CONFIG_DIR / "gmail-token.json"),
    )
).expanduser()


# Gmail API permissions
GMAIL_SCOPES = (
    "https://www.googleapis.com/auth/gmail.compose",
)


# OAuth callback configured in Google Cloud Console
OAUTH_REDIRECT_URI = (
    "http://localhost:8001/api/v1/gmail/oauth/callback"
)


def validate_oauth_client_file() -> None:
    """Ensure the OAuth client credentials file exists."""

    if not OAUTH_CLIENT_FILE.is_file():
        raise FileNotFoundError(
            "Google OAuth client credentials file not found. "
            f"Expected location: {OAUTH_CLIENT_FILE}"
        )