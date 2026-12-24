# Google Drive storage

OpenCarbon can store its workspace database in a folder named **OpenCarbon Workspace** in the Google account you authorize. The folder contains `workspace.sqlite`, which holds profiles, activities, factors, scenarios, memberships and the activity log. Reports are generated for download from those records. The portal does not upload original CSV files separately.

## Connect the Drive account

1. In Google Cloud Console, enable the Google Drive API and configure the OAuth consent screen.
2. Create an OAuth client of type **Desktop app** and download its JSON file. Use an account allowed by your consent screen. Testing mode can cause refresh tokens to expire after seven days, so configure the consent screen for ongoing use as appropriate.
3. In the OpenCarbon project environment, install the requirements and run `python scripts/connect_drive.py`. Enter the downloaded JSON path and authorize the Google account that should own the folder.
4. The script writes `.streamlit/drive_credentials.toml` locally. Copy its `[google_drive]` section into the host's secrets manager alongside the existing `[auth]` configuration. Never commit either file or share its contents in chat.
5. Configure Streamlit OIDC sign-in as described in the README. Both collaborators sign in through the same provider with verified email addresses. Restart the app after configuring secrets.
6. Create a workspace, then add the second account under **Access & activity log** as an editor or viewer.

The Drive permission is limited to files created or opened by the app. The folder is created in the authorized account's My Drive. Workspace roles control portal access. Collaborators do not need access to the underlying database file.

## Hosting limits

Run one application process with one replica. The app loads the Drive database at startup and writes the complete database after each change. Multiple processes or external edits can overwrite changes. Keep backups and avoid editing or replacing the database in Drive while the app runs. For a production service with multiple replicas, use a managed transactional database and optionally export backups to Drive.

Without the Drive and sign-in secrets, the portal remains in session based demo mode. Configured Drive access failures stop access instead of silently switching to temporary storage.
