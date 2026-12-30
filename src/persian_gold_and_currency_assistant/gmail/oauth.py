"""Google OAuth service for Gmail integration."""

import os
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials

from persian_gold_and_currency_assistant.gmail.config import (
    GMAIL_SCOPES,
    OAUTH_CLIENT_FILE,
    OAUTH_REDIRECT_URI,
    TOKEN_FILE,
    validate_oauth_client_file,
)


class GmailOAuthError(Exception):
    """Raised when Gmail OAuth authentication fails."""


class GmailOAuthService:
    """Manage the Google OAuth authorization flow."""

    STATE_TTL_SECONDS = 600

    def __init__(self) -> None:
        self._pending_flows: dict[str, tuple[Flow, float]] = {}

    def _create_flow(self) -> Flow:
        """Create a Google OAuth flow."""

        validate_oauth_client_file()

        return Flow.from_client_secrets_file(
            str(OAUTH_CLIENT_FILE),
            scopes=list(GMAIL_SCOPES),
            redirect_uri=OAUTH_REDIRECT_URI,
        )

    def _cleanup_expired_flows(self) -> None:
        """Remove expired authorization flows."""

        now = time.monotonic()

        expired_states = [
            state
            for state, (_, created_at) in self._pending_flows.items()
            if now - created_at > self.STATE_TTL_SECONDS
        ]

        for state in expired_states:
            self._pending_flows.pop(state, None)

    def start_authorization(self) -> str:
        """Generate the Google authorization URL."""

        self._cleanup_expired_flows()

        flow = self._create_flow()

        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )

        self._pending_flows[state] = (
            flow,
            time.monotonic(),
        )

        return authorization_url

    def complete_authorization(
        self,
        authorization_response: str,
        state: str,
    ) -> Credentials:
        """Validate OAuth state and exchange the authorization code."""

        self._cleanup_expired_flows()

        pending = self._pending_flows.pop(state, None)

        if pending is None:
            raise GmailOAuthError(
                "Invalid, expired, or already used OAuth state."
            )

        flow, _ = pending

        try:
            flow.fetch_token(
                authorization_response=authorization_response
            )

        except Exception as exc:
            import logging

            logging.getLogger(__name__).exception(
                "Google OAuth token exchange failed. "
                "Exception type: %s. Details: %s",
                type(exc).__name__,
                str(exc),
            )

            raise GmailOAuthError(
                "Google OAuth token exchange failed."
            ) from exc


        credentials = flow.credentials

        if not credentials or not credentials.valid:
            raise GmailOAuthError(
                "Google did not return valid credentials."
            )

        self._save_credentials(credentials)

        return credentials

    @staticmethod
    def _save_credentials(credentials: Credentials) -> None:
        """Save OAuth credentials securely and atomically."""

        token_path = Path(TOKEN_FILE)
        token_path.parent.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700,
        )

        file_descriptor, temporary_path = tempfile.mkstemp(
            prefix=".gmail-token-",
            suffix=".tmp",
            dir=token_path.parent,
        )

        try:
            os.fchmod(file_descriptor, 0o600)

            with os.fdopen(
                file_descriptor,
                "w",
                encoding="utf-8",
            ) as token_file:
                token_file.write(credentials.to_json())

            os.replace(temporary_path, token_path)

            os.chmod(token_path, 0o600)

        except Exception:
            try:
                os.close(file_descriptor)
            except OSError:
                pass

            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass

            raise

    @staticmethod
    def get_authorization_host(url: str) -> str:
        """Return the host of an authorization URL."""

        return urlparse(url).netloc