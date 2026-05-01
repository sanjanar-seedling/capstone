def format_response(data):
    return {"data": data}


def should_send_emails():
    """Return True if the app is configured to actually send emails.

    Reads the `SEND_EMAILS` setting from `config.settings` which checks the
    `SEND_EMAILS` environment variable. Default is False (draft-only).
    """
    try:
        from config import settings
        return bool(getattr(settings, "SEND_EMAILS", False))
    except Exception:
        return False
