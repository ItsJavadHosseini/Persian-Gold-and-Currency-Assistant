
"""Gmail draft creation service."""

import base64
from email.message import EmailMessage

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from persian_gold_and_currency_assistant.gmail.config import (
    GMAIL_SCOPES,
    TOKEN_FILE,
)
from persian_gold_and_currency_assistant.gmail.oauth import (
    GmailOAuthService,
)


class GmailDraftError(Exception):
    """Raised when Gmail draft creation fails."""


class GmailDraftService:
    """Create email drafts without sending messages."""

    @staticmethod
    def _load_credentials() -> Credentials:
        """Load and refresh stored Google credentials."""

        if not TOKEN_FILE.is_file():
            raise GmailDraftError(
                "Gmail is not connected. Authorize Gmail first."
            )

        try:
            credentials = Credentials.from_authorized_user_file(
                str(TOKEN_FILE),
                scopes=list(GMAIL_SCOPES),
            )

            if credentials.expired:
                if not credentials.refresh_token:
                    raise GmailDraftError(
                        "Gmail credentials expired. "
                        "Please reconnect your Gmail account."
                    )

                credentials.refresh(Request())

                GmailOAuthService._save_credentials(
                    credentials
                )

            if not credentials.valid:
                raise GmailDraftError(
                    "Gmail credentials are not valid. "
                    "Please reconnect your Gmail account."
                )

            return credentials

        except GmailDraftError:
            raise

        except RefreshError as exc:
            raise GmailDraftError(
                "Could not refresh Gmail credentials. "
                "Please reconnect your Gmail account."
            ) from exc

        except Exception as exc:
            raise GmailDraftError(
                "Could not load Gmail credentials."
            ) from exc

    @staticmethod
    def _build_message(
        to: str,
        subject: str,
        body: str,
        cc: str | None = None,
        bcc: str | None = None,
    ) -> str:
        """Build and encode an RFC-compliant email message."""

        if not to or not to.strip():
            raise ValueError("Recipient email is required.")

        if not subject or not subject.strip():
            raise ValueError("Email subject is required.")

        if not body or not body.strip():
            raise ValueError("Email body is required.")

        message = EmailMessage()

        message["To"] = to.strip()
        message["Subject"] = subject.strip()

        if cc and cc.strip():
            message["Cc"] = cc.strip()

        if bcc and bcc.strip():
            message["Bcc"] = bcc.strip()

        message.set_content(body)

        encoded_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("utf-8")

        return encoded_message

    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str | None = None,
        bcc: str | None = None,
    ) -> dict[str, str]:
        """Create a Gmail draft without sending it."""

        try:
            raw_message = self._build_message(
                to=to,
                subject=subject,
                body=body,
                cc=cc,
                bcc=bcc,
            )

            credentials = self._load_credentials()

            gmail = build(
                "gmail",
                "v1",
                credentials=credentials,
                cache_discovery=False,
            )

            result = (
                gmail.users()
                .drafts()
                .create(
                    userId="me",
                    body={
                        "message": {
                            "raw": raw_message,
                        }
                    },
                )
                .execute()
            )

            message = result.get("message", {})

            return {
                "status": "created",
                "draft_id": result["id"],
                "thread_id": message.get("threadId", ""),
            }

        except GmailDraftError:
            raise

        except ValueError:
            raise

        except HttpError as exc:
            raise GmailDraftError(
                "Gmail API rejected the draft creation request."
            ) from exc

        except Exception as exc:
            raise GmailDraftError(
                "Could not create Gmail draft."
            ) from exc
