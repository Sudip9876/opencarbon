# OpenCarbon

**Carbon Accounting & Circular Economy Intelligence Platform** — a Streamlit MVP for an Indian flooring tile manufacturing demonstration.

> Demo data: the company and activity records are synthetic. Emission factors are provisional illustrations and are not official or verified values. Do not use this demo for external disclosure.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Open the local URL printed by Streamlit. Run tests with `pytest -q`.

## Modules

- Overview and selected corporate inventory (Scopes 1, 2 and selected Scope 3)
- Waste composition, treatment, recycling and landfill diversion
- Cradle-to-gate conventional vs waste-derived tile comparison
- Decarbonisation scenario sliders
- Factor register, methodology and CSV/PDF sample report downloads

## Boundaries and factor quality

Calculations use kg CO2e internally, then convert to tonnes. The sample factor file is replaceable and visibly marked provisional. Scope 2 is location-based only. Unimplemented Scope 3 categories are excluded, not zero. Waste treatment emissions are separate from avoided-emissions estimates. Read `docs/` before adapting this MVP.

## Data upload

CSV upload is available in the inventory workspace for preview. The demo calculators remain user-editable; map imported columns and verify units before using uploaded values in a formal inventory.

## Collaboration

Two-member project responsibilities (names intentionally omitted):

- **Member A:** accounting methodology, factor research, scope calculations, waste and product footprint validation.
- **Member B:** application architecture, dashboard, data processing, tests and deployment.

Suggested branches: `feature/carbon-accounting`, `feature/waste-accounting`, `feature/product-footprint`, `feature/dashboard`, `feature/reporting`.

## Streamlit Community Cloud

Push this folder to a GitHub repository, then create a Streamlit Community Cloud app using `dashboard/app.py` as the entry point. Dependencies are in `requirements.txt`. Add no secrets for this demo.

## Firebase hosting option

This Streamlit app needs a Python server. Firebase Hosting serves static files, so use Cloud Run for the app container and Firebase Hosting as the public front door. `Dockerfile` and `firebase.json` are provided. Deploy the container as a Cloud Run service named `opencarbon` in `us-central1`, allow unauthenticated access for a public demo, then initialize Firebase Hosting in this project and deploy `firebase.json` with the Firebase CLI. Firebase Hosting will proxy requests to that Cloud Run service. This requires a Firebase/Google Cloud project with billing enabled for Cloud Run, plus `gcloud` and `firebase` CLI login. Verify region/service name in `firebase.json` matches the deployed Cloud Run service.

## Five-minute demo script

1. (0:00) Introduce the problem: manufacturing teams need a transparent view of direct energy, purchased power, supply chain and material flows.
2. (0:45) Show the Overview: synthetic FY 2025 sample inventory and scope distribution; call out the visible DEMO DATA warning.
3. (1:30) Open corporate accounting: adjust diesel, LPG and electricity inputs; explain activity × factor, kg-to-tonne conversion and provisional factors.
4. (2:30) Show waste flows: recycling rate and treatment emissions; explain that avoided virgin production is not subtracted from inventory.
5. (3:20) Compare tile footprints: equal assumed tile function, cradle-to-gate boundary, recycled-content allocation and uncertainty.
6. (4:15) Adjust scenario levers and show baseline vs improved emissions. Close with CSV/PDF report downloads and the factor verification needed for a real inventory.
