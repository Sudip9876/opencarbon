# Hosted single-client pilot

1. Agree the reporting boundary, period, intended use and data permissions.
2. Configure Streamlit OIDC with verified email claims as described in the
   project README. Register the exact HTTPS callback URL.
3. Set `OPENCARBON_DB_PATH` to an absolute file path on a persistent volume.
   Run one instance only. Keep `OPENCARBON_DEMO` unset for shared use.
4. Restrict access to the volume and secrets. Configure HTTPS, backups,
   restore procedures, monitoring and an incident contact.
5. Sign in as the owner, create the workspace and add verified editors or
   viewers under Access & activity log. Confirm access with each account.
6. Review factor sources, units, geography, year, GWP basis and exclusions
   with a qualified reviewer. Record approval separately.
7. Run acceptance checks before sharing exports with the client.

The Dockerfile supports a single-instance deployment. SQLite needs persistent
storage and cannot safely be shared across independent replicas. Streamlit
session demos have no durable storage. No certification or regulatory
compliance is implied by a generated report.
