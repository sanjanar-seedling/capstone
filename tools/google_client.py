import os
from googleapiclient.discovery import build

def get_google_service(api_name="customsearch", version="v1", developerKey=None):
    developerKey = developerKey or os.getenv("GOOGLE_API_KEY")
    return build(api_name, version, developerKey=developerKey)
