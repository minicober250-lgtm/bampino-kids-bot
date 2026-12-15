import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials(
    None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"],
    scopes=["https://www.googleapis.com/auth/youtube.upload"],
)

youtube = build("youtube", "v3", credentials=creds)

body = {
    "snippet": {
        "title": "Test video",
        "description": "Test upload",
        "categoryId": "24",
    },
    "status": {
        "privacyStatus": "private",
        "selfDeclaredMadeForKids": True,
    },
}

media = MediaFileUpload("test.mp4", mimetype="video/mp4", resumable=True)
request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
response = request.execute()
print("Uploaded video id:", response["id"])
