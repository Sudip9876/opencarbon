# OpenCarbon

## Client pilot demo

On Windows, double-click `START-DEMO.bat` and open
http://127.0.0.1:8502. The launcher forces isolated, in-memory demo mode.
Use fictional data only. Follow [the installation guide](client-kit/INSTALLATION.md)
for the walkthrough and [deployment guide](client-kit/DEPLOYMENT.md) for
authenticated shared storage.

The **Client review checklist** flags illustrative factors and records the
human checks needed before disclosure. Its selections are session-only.
Reports require independent review and do not provide certification.

The [sales playbook](client-kit/SALES-PLAYBOOK.md), [support terms draft](client-kit/SUPPORT-TERMS-DRAFT.md)
and [sales brochure](client-kit/sales-page.html) support a scoped pilot.
Replace the brochure's contact placeholder before publishing.

Create a source handover archive with `python tools/package_release.py`.
The script uses an explicit file allowlist and excludes local databases and secrets.

A workspace based carbon accounting portal for companies of different sizes. Start with the three fictional workspaces in demo mode, or create a company profile and enter your own activity data.

## Run locally

Requires Python 3.11 or later.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run dashboard/app.py
```

Open the URL printed in the terminal. Using the Python module also works when the Streamlit command is not on PATH.

## Explore the portal

1. Select a fictional company in the sidebar, or open **Company settings** to create a workspace.
2. Set the company, reporting period and organisational boundary.
3. In **Activity records**, enter quantities or upload a CSV using the provided template. Save to calculate the inventory.
4. Review **Corporate inventory** and **Emission factors**. Replace illustrative factors with appropriate sourced values and years.
5. Use **Scenarios** to model reductions by activity. Save a named scenario to compare it later.
6. Download the scope summary, detail CSV or PDF from **Reports & exports**.
7. Explore waste treatment and the illustrative tile product model separately. These explorers do not alter the corporate inventory.

The inventory uses quantity × factor in kg CO₂e and displays tonnes CO₂e. Scope 2 is location based. Scope 3 covers entered categories only; absent sources are not zero. The factors are illustrative unless replaced by the user and are not independently verified. Review source, geography, year, GWP basis, units and boundaries before disclosure. Refrigerants, process emissions and other unimplemented sources are excluded. This model is not a certified reporting system.

## Demo versus shared workspaces

For permanent storage in your Google account, follow [Google Drive storage](docs/google_drive_setup.md). This requires Google OAuth credentials and portal sign-in configuration on the host. The Drive mode supports a single application instance.

Without authentication configuration the portal creates an isolated, in-memory database for each browser session. Changes disappear when the session ends. Do not enter confidential company data into a public demo.

For a shared model, configure Streamlit OIDC and a persistent SQLite database on a **single server instance**. The identity provider must return a verified email claim. Each workspace has an owner; the owner can add verified account emails as editors or viewers under **Access & activity log**. Adding a member grants access on their next sign-in; it does not send an invitation email. Editors can update data; viewers can read and export. Changes are recorded in the workspace activity log.

### Configure sign-in

Register an OIDC web application with your identity provider. In the provider, configure the exact callback URL for your deployment, for example `https://YOUR-HOST/oauth2callback` (or `http://localhost:8501/oauth2callback` locally). Configure the provider to return verified email claims.

Create `.streamlit/secrets.toml` locally or use the host's secrets manager:

```toml
[auth]
redirect_uri = "https://YOUR-HOST/oauth2callback"
cookie_secret = "GENERATE_A_LONG_RANDOM_SECRET"
client_id = "YOUR_OIDC_CLIENT_ID"
client_secret = "YOUR_OIDC_CLIENT_SECRET"
server_metadata_url = "YOUR_PROVIDER_OIDC_DISCOVERY_URL"
```

Set the environment variable `OPENCARBON_DB_PATH` to a writable file on a persistent volume, for example `/data/opencarbon.sqlite`. On Windows, use a full path to a directory that already exists. Keep secrets and database files out of Git. Back up the database and restrict filesystem access.

Sign in with the owner account, create a workspace, then add the second account as editor or viewer. Both accounts must sign in through the same configured identity provider. No shared database is enabled without OIDC configuration and a database path.

## Hosting

Streamlit Community Cloud is suitable for a public, session based portfolio demo. Deploy `dashboard/app.py` from this repository. It does not provide the persistent volume required by this shared SQLite setup.

For the shared model, use a host that supports a persistent volume and a single application instance, configure OIDC and mount the volume before starting the container. The included Dockerfile runs the Streamlit server on port 8080 by default. Keep the volume across deployments and back it up. Do not scale this SQLite deployment across replicas or rely on an ephemeral container filesystem.

Firebase Hosting serves static content; it cannot run the Python server itself. The included Firebase files describe an optional front door for a Cloud Run demo. Cloud Run's ordinary container filesystem is ephemeral. For a production service, migrate workspace storage to a managed database, add operational monitoring, tenant isolation and security review, and implement formal factor governance and backup recovery before onboarding customers.

## Project layout

- `dashboard/app.py` and `dashboard/portal.py`: portal and navigation
- `src/inventory.py`: activity validation and calculation
- `src/portal_store.py`: workspace access, storage and change history
- `src/waste_accounting.py` and `src/product_footprint.py`: separate explorers
- `docs/`: methodology, assumptions and limitations
