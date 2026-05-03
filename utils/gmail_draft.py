"""Utility functions for creating Gmail draft messages."""

import base64
from email.mime.text import MIMEText
from typing import Dict, Any


def create_gmail_draft(to: str, subject: str, body: str) -> Dict[str, Any]:
    """Generate a Gmail draft message for use with Gmail API.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body (plain text)

    Returns:
        Dictionary with 'raw' key containing base64url-encoded message,
        formatted for Gmail API draft creation.

    Example:
        >>> draft = create_gmail_draft(
        ...     to="investor@example.com",
        ...     subject="Follow-up on investment",
        ...     body="Thanks for the update. We're ready to move forward."
        ... )
        >>> # Use draft['raw'] with Gmail API: service.users().drafts().create(userId='me', body={'message': draft})
    """
    message = MIMEText(body)
    message["to"] = to
    message["subject"] = subject

    # Encode message to bytes, then base64url encode
    raw_message_bytes = message.as_bytes()
    raw_message_b64 = base64.urlsafe_b64encode(raw_message_bytes).decode("utf-8")

    return {
        "raw": raw_message_b64,
        "to": to,
        "subject": subject,
    }


def create_gmail_message(to: str, subject: str, body: str) -> str:
    """Generate a Gmail message and return the base64url-encoded raw message.

    This is a simpler version that returns just the encoded message string.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body (plain text)

    Returns:
        Base64url-encoded message string ready for Gmail API.

    Example:
        >>> raw = create_gmail_message(
        ...     to="customer@example.com",
        ...     subject="Dashboard issue resolved",
        ...     body="The dashboard is now accessible. Please try again."
        ... )
        >>> # Use with: service.users().messages().send(userId='me', body={'raw': raw})
    """
    draft = create_gmail_draft(to, subject, body)
    return draft["raw"]
