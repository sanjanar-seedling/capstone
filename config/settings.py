import os

APP_NAME = os.getenv("APP_NAME", "Founders Intelligence Agent")
PORT = int(os.getenv("PORT", 8000))
# Whether the application is allowed to send emails. Set to 'true' to enable sending.
# Default is False (draft-only).
SEND_EMAILS = os.getenv("SEND_EMAILS", "false").lower() in ("1", "true", "yes")
