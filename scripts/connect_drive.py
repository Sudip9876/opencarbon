"""Run locally to authorize the OpenCarbon Google Drive connection."""
import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow


def main():
    client_file = Path(input("Path to Google desktop OAuth client JSON: ").strip().strip('"'))
    flow = InstalledAppFlow.from_client_secrets_file(
        str(client_file), ["https://www.googleapis.com/auth/drive.file"])
    credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not credentials.refresh_token:
        raise RuntimeError("Google did not return a refresh token. Reauthorize the app.")
    output = Path(".streamlit/drive_credentials.toml")
    output.parent.mkdir(parents=True, exist_ok=True)
    values = {"client_id": credentials.client_id, "client_secret": credentials.client_secret,
              "refresh_token": credentials.refresh_token}
    with output.open("x", encoding="utf-8") as file:
        file.write("[google_drive]\n")
        for key, value in values.items():
            file.write(f"{key} = {json.dumps(value)}\n")
    print(f"Credentials saved to {output}. Add this section to the host's secrets manager.")


if __name__ == "__main__":
    main()
