"""Single instance Google Drive persistence for the workspace database."""
import io
import threading

LOCK = threading.RLock()


class DriveStorage:
    def __init__(self, config):
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        credentials = Credentials(
            token=None,
            refresh_token=config["refresh_token"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=config["client_id"],
            client_secret=config["client_secret"],
            scopes=["https://www.googleapis.com/auth/drive.file"],
        )
        self.api = build("drive", "v3", credentials=credentials, cache_discovery=False)
        self.folder = self.find_or_create_folder()
        self.file_id = self.find_database()

    def find_or_create_folder(self):
        query = ("trashed = false and name = 'OpenCarbon Workspace' and "
                 "mimeType = 'application/vnd.google-apps.folder'")
        files = self.api.files().list(q=query, fields="files(id)", pageSize=100).execute()["files"]
        if len(files) > 1:
            raise RuntimeError("Multiple OpenCarbon folders found. Resolve duplicates in Drive.")
        if files:
            return files[0]["id"]
        return self.api.files().create(
            body={"name": "OpenCarbon Workspace", "mimeType": "application/vnd.google-apps.folder"},
            fields="id").execute()["id"]

    def find_database(self):
        query = f"trashed = false and '{self.folder}' in parents and name = 'workspace.sqlite'"
        files = self.api.files().list(q=query, fields="files(id)", pageSize=100).execute()["files"]
        if len(files) > 1:
            raise RuntimeError("Multiple workspace databases found in Drive.")
        return files[0]["id"] if files else None

    def download(self):
        if not self.file_id:
            return None
        return self.api.files().get_media(fileId=self.file_id).execute()

    def upload(self, contents):
        from googleapiclient.http import MediaIoBaseUpload

        media = MediaIoBaseUpload(io.BytesIO(contents), mimetype="application/octet-stream", resumable=False)
        if self.file_id:
            self.api.files().update(fileId=self.file_id, media_body=media).execute()
        else:
            result = self.api.files().create(
                body={"name": "workspace.sqlite", "parents": [self.folder]},
                media_body=media, fields="id").execute()
            self.file_id = result["id"]


class DriveDatabase:
    def __init__(self, config):
        import sqlite3

        self.drive = DriveStorage(config)
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        contents = self.drive.download()
        if contents:
            self.connection.deserialize(contents)

    def persist(self):
        self.drive.upload(self.connection.serialize())
