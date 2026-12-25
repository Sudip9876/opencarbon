"""Workspace portal for OpenCarbon."""
import io
import math
import os
import re
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from src.inventory import ACTIVITY_SPECS, calculate_inventory, apply_factor_register
from src.exports import spreadsheet_csv
from src.portal_store import WorkspaceStore
from src.waste_accounting import WASTE_FACTORS, calculate_waste
from src.product_footprint import product_footprint
from src.drive_storage import DriveDatabase

SCOPE_COLORS = {"Scope 1": "#176B55", "Scope 2": "#B77C20", "Scope 3": "#52769A"}
SECTORS = ["Manufacturing", "Food & agriculture", "Transport & logistics",
           "Construction", "Retail & services", "Education", "Other"]
BOUNDARIES = ["Operational control", "Financial control", "Equity share"]


def records(rows):
    return pd.DataFrame(rows, columns=["period", "activity", "quantity", "unit"])


def sample_rows(quantities):
    return [{"period": "2025-01", "activity": name, "quantity": qty,
             "unit": ACTIVITY_SPECS[name]["unit"]} for name, qty in quantities.items()]


@st.cache_resource
def drive_database():
    return DriveDatabase(dict(st.secrets["google_drive"]))


def open_store():
    demo_only = os.environ.get("OPENCARBON_DEMO", "").lower() == "true"
    try:
        auth_configured = not demo_only and bool(st.secrets.get("auth"))
    except (FileNotFoundError, KeyError):
        auth_configured = False
    try:
        drive_configured = not demo_only and bool(st.secrets.get("google_drive"))
    except (FileNotFoundError, KeyError):
        drive_configured = False
    if drive_configured and not auth_configured:
        st.error("Configure portal sign-in before enabling shared Google Drive storage.")
        st.stop()
    if auth_configured:
        if not st.user.is_logged_in:
            st.title("OpenCarbon")
            st.write("Sign in to access your carbon accounting workspaces.")
            st.button("Sign in", on_click=st.login, type="primary")
            st.stop()
        email = str(getattr(st.user, "email", "")).strip().lower()
        if not email or not getattr(st.user, "email_verified", False):
            st.error("Your identity provider must supply a verified email address.")
            if st.button("Sign out"):
                st.logout()
            st.stop()
        if drive_configured:
            try:
                database = drive_database()
                return WorkspaceStore(database.connection, email, database.persist), True
            except Exception:
                st.error("Google Drive storage could not be opened. Check the host's Drive credentials and permissions.")
                st.stop()
        path = os.environ.get("OPENCARBON_DB_PATH", "").strip()
        if not path:
            st.error("Shared storage is not configured. Set OPENCARBON_DB_PATH on a persistent volume.")
            st.stop()
        connection_key = (email, path)
    else:
        email, path = "demo@local.invalid", ":memory:"
        connection_key = (email, path)
    if st.session_state.get("connection_key") != connection_key:
        if "portal_connection" in st.session_state:
            st.session_state.portal_connection.close()
        try:
            connection = sqlite3.connect(path, timeout=15, check_same_thread=False)
            store = WorkspaceStore(connection, email)
        except sqlite3.Error:
            st.error("The workspace database could not be opened. Check the configured storage path.")
            st.stop()
        st.session_state.portal_connection = connection
        st.session_state.connection_key = connection_key
        if not auth_configured:
            for name, sector, quantities in [
                ("TileWorks Manufacturing", "Manufacturing", {"Electricity": 150000, "Diesel": 4300, "LPG": 740, "Purchased goods": 85000}),
                ("GreenLeaf Foods", "Food & agriculture", {"Electricity": 93000, "Diesel": 1800, "LPG": 1480, "Purchased goods": 61000}),
                ("SwiftRoute Logistics", "Transport & logistics", {"Electricity": 27000, "Diesel": 13800, "Upstream transport": 42000}),
                ("MetroBuild Construction", "Construction", {"Electricity": 68000, "Diesel": 9200, "Purchased goods": 125000, "Waste treatment": 32}),
                ("UrbanCart Retail", "Retail & services", {"Electricity": 42000, "Petrol": 2400, "Business travel": 16000, "Employee commuting": 35000}),
            ]:
                wid = store.create({"name": name, "sector": sector, "country": "India",
                                    "period": "FY 2025", "boundary": "Operational control", "demo": True})
                store.save(wid, "activities", sample_rows(quantities))
    return WorkspaceStore(st.session_state.portal_connection, email), auth_configured


def profile_form(store, workspace=None, profile=None):
    profile = profile or {}
    with st.form("profile_form_" + (workspace or "new")):
        name = st.text_input("Company name", value=profile.get("name", ""))
        a, b = st.columns(2)
        sector = a.selectbox("Sector", SECTORS, index=SECTORS.index(profile.get("sector", "Other")))
        country = b.text_input("Country", value=profile.get("country", ""))
        c, d = st.columns(2)
        period = c.text_input("Reporting period", value=profile.get("period", ""))
        boundary = d.selectbox("Organisational boundary", BOUNDARIES,
                               index=BOUNDARIES.index(profile.get("boundary", BOUNDARIES[0])))
        submit = st.form_submit_button("Save profile" if workspace else "Create workspace", type="primary")
    if submit:
        if not name.strip() or not country.strip() or not period.strip():
            st.error("Enter a company name, country and reporting period.")
            return
        value = {"name": name.strip(), "sector": sector, "country": country.strip(),
                 "period": period.strip(), "boundary": boundary, "demo": profile.get("demo", False)}
        if workspace:
            store.save(workspace, "profile", value)
            st.success("Company profile saved.")
        else:
            wid = store.create(value)
            st.session_state.pending_workspace = wid
            st.rerun()


def chart_layout(fig):
    fig.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                      font=dict(color="#24352D"), margin=dict(l=12, r=12, t=20, b=12),
                      legend_title_text="")
    return fig


def scope_summary(result):
    if result.empty:
        return pd.DataFrame(columns=["scope", "emissions_kgco2e"])
    return result.groupby("scope", as_index=False)["emissions_kgco2e"].sum()


def show_heading(kicker, title, description):
    st.caption(kicker.upper())
    st.title(title)
    st.write(description)


def main():
    st.set_page_config(page_title="OpenCarbon | Carbon workspace", page_icon="🌿", layout="wide")
    store, shared = open_store()
    st.sidebar.title("🌿 OpenCarbon")
    st.sidebar.caption("CARBON WORKSPACE")
    if shared:
        st.sidebar.caption("Signed in: " + store.identity)
        if store.persist:
            st.sidebar.caption("Storage · Google Drive")
        if st.sidebar.button("Sign out"):
            st.logout()
    else:
        st.sidebar.info("Demo mode · changes last for this browser session.")
    workspaces = store.list_workspaces()
    if not workspaces:
        show_heading("Getting started", "Create your first workspace",
                     "A workspace holds one company profile, its activity records and scenarios.")
        profile_form(store)
        st.stop()
    ids = [w["id"] for w in workspaces]
    names = {w["id"]: w["profile"]["name"] for w in workspaces}
    if "pending_workspace" in st.session_state:
        pending = st.session_state.pop("pending_workspace")
        st.session_state.workspace_picker = pending if pending in ids else ids[0]
    if st.session_state.get("workspace_picker") not in ids:
        st.session_state.pop("workspace_picker", None)
    workspace = st.sidebar.selectbox("Company workspace", ids, format_func=names.get, key="workspace_picker")
    role = store.role(workspace)
    editable = role in ("owner", "editor")
    data = store.load(workspace)
    profile = data["profile"]
    raw = records(data["activities"])
    result = calculate_inventory(raw) if not raw.empty else pd.DataFrame()
    if not result.empty:
        try:
            result = apply_factor_register(result, data["factors"])
        except ValueError as exc:
            st.error(f"Invalid saved factor register. Ask the workspace owner to review it. {exc}")
            result = pd.DataFrame()
    summary = scope_summary(result)
    totals = dict(zip(summary["scope"], summary["emissions_kgco2e"]))
    total = sum(totals.values())
    st.sidebar.caption("Role: " + role.title())
    if profile.get("demo"):
        st.sidebar.caption("Fictional example company")

    def overview():
        show_heading(profile["period"] + " · " + profile["country"], profile["name"],
                     "Your carbon accounting overview for the selected reporting period.")
        if profile.get("demo"):
            st.info("Fictional example workspace. Create a company in Company settings to use your own data.")
        if not result.empty and (result["factor_status"] == "Illustrative").any():
            st.warning("This inventory uses illustrative factors. Review Emission factors before external disclosure.")
        if result.empty:
            st.info("Add activity records to calculate your first inventory.")
            return
        cols = st.columns(4)
        cols[0].metric("Selected inventory", f"{total / 1000:,.2f} tCO₂e")
        for col, scope in zip(cols[1:], SCOPE_COLORS):
            col.metric(scope, f"{totals[scope] / 1000:,.2f} tCO₂e" if scope in totals else "Not entered")
        st.divider()
        left, right = st.columns([1.35, 1])
        with left:
            st.subheader("Emissions by scope")
            chart = summary.copy()
            chart["tCO₂e"] = chart["emissions_kgco2e"] / 1000
            fig = px.bar(chart, x="scope", y="tCO₂e", color="scope", color_discrete_map=SCOPE_COLORS)
            fig.update_layout(showlegend=False)
            st.plotly_chart(chart_layout(fig), theme=None, width="stretch")
        with right:
            st.subheader("Inventory coverage")
            for scope in SCOPE_COLORS:
                st.write(f"**{scope}** · {'Records entered' if scope in totals else 'No records'}")
            st.caption("Coverage indicates entered records only. Other sources may still be missing.")
            st.warning("Review factor sources and boundaries before disclosure.")
        st.subheader("Largest sources")
        sources = result.groupby(["activity", "scope"], as_index=False)["emissions_kgco2e"].sum()
        sources["tCO₂e"] = sources["emissions_kgco2e"] / 1000
        st.dataframe(sources.sort_values("tCO₂e", ascending=False)[["activity", "scope", "tCO₂e"]],
                     hide_index=True, width="stretch")

    def settings():
        show_heading("Workspace", "Company settings", "Maintain your reporting boundary and create company workspaces.")
        if editable:
            profile_form(store, workspace, profile)
        else:
            st.json(profile)
        st.divider()
        with st.expander("Create another company workspace"):
            profile_form(store)

    def activities():
        show_heading("Data intake", "Activity records", "Enter quantities from bills, fuel logs and supplier records. Each row uses one activity and period.")
        template = records(sample_rows({"Electricity": 0, "Diesel": 0, "Purchased goods": 0}))
        template["quantity"] = template["quantity"].astype(float)
        st.download_button("Download CSV template", template.to_csv(index=False), "activity-template.csv", "text/csv")
        with st.expander("How to upload company data"):
            st.markdown(
                "1. Create or select the company in Company settings and the sidebar.\n"
                "2. Download the template and open it in Excel or Google Sheets.\n"
                "3. Replace the example quantities with your own data. Keep the four column names. "
                "Use one row per activity and period, and the supported unit shown below.\n"
                "4. Export as CSV and upload it here. Review the table.\n"
                "5. Select Save and calculate inventory. This replaces the selected company's activity table.\n"
                "6. Open Corporate inventory to review results and Emission factors to review assumptions."
            )
        st.caption("Supported units: " + "; ".join(f"{k}: {v['unit']}" for k, v in ACTIVITY_SPECS.items()))
        if not editable:
            st.dataframe(raw, hide_index=True, width="stretch")
            return
        upload = st.file_uploader("Import CSV to replace the current table", type="csv", key="upload_" + workspace)
        if upload:
            try:
                draft = pd.read_csv(upload)
                calculate_inventory(draft)
            except (ValueError, pd.errors.ParserError, UnicodeError) as exc:
                st.error(str(exc))
                return
        else:
            draft = raw if not raw.empty else template
        edited = st.data_editor(draft, num_rows="dynamic", width="stretch",
                                key="editor_" + workspace,
                                column_config={"activity": st.column_config.SelectboxColumn(options=list(ACTIVITY_SPECS)),
                                               "quantity": st.column_config.NumberColumn(min_value=0)})
        if st.button("Save and calculate inventory", type="primary"):
            try:
                clean = edited[["period", "activity", "quantity", "unit"]].copy()
                calculate_inventory(clean)
                clean["quantity"] = pd.to_numeric(clean["quantity"])
                store.save(workspace, "activities", clean.to_dict("records"))
                st.success("Activity records saved.")
                st.rerun()
            except (ValueError, KeyError) as exc:
                st.error(str(exc))
        st.caption("Saving replaces the workspace activity table. Zero quantities are included as entered records.")

    def inventory():
        show_heading("Accounting", "Corporate inventory", "Activity quantities multiplied by provisional emission factors.")
        if result.empty:
            st.info("Add activity records first.")
            return
        scope = st.selectbox("Scope filter", ["All scopes", *SCOPE_COLORS])
        view = result if scope == "All scopes" else result[result.scope == scope]
        st.dataframe(view, hide_index=True, width="stretch")
        st.metric("Selected emissions", f"{view.emissions_kgco2e.sum() / 1000:,.2f} tCO₂e")
        st.download_button("Export calculated records", view.to_csv(index=False), "inventory.csv", "text/csv")
        st.caption("Scope 2 is location based. Scope 3 includes only entered categories. Unentered sources are not zero.")

    def factors():
        show_heading("Methodology", "Emission factors", "Review the factor register and replace illustrative values with sourced factors for your reporting context.")
        rows = []
        for activity, spec in ACTIVITY_SPECS.items():
            custom = data["factors"].get(activity, {})
            rows.append({"activity": activity, "unit": "kg CO₂e / " + spec["unit"],
                         "factor": custom.get("factor", spec["factor"]),
                         "source": custom.get("source", "Illustrative default"),
                         "year": custom.get("year", "Unspecified")})
        frame = pd.DataFrame(rows)
        if not editable:
            st.dataframe(frame, hide_index=True, width="stretch")
            return
        edited = st.data_editor(frame, hide_index=True, width="stretch",
                                disabled=["activity", "unit"], key="factors_" + workspace,
                                column_config={"factor": st.column_config.NumberColumn(min_value=0, format="%.5f")})
        if st.button("Save factor register", type="primary"):
            overrides = {}
            for row in edited.to_dict("records"):
                activity = row["activity"]
                source, year = str(row["source"]).strip(), str(row["year"]).strip()
                factor = row["factor"]
                if pd.isna(factor) or not math.isfinite(factor) or factor < 0 or not source or not year:
                    st.error("Each factor needs a nonnegative value, source and year.")
                    return
                if (factor != ACTIVITY_SPECS[activity]["factor"] or source != "Illustrative default"
                        or year != "Unspecified"):
                    if source == "Illustrative default" or year == "Unspecified":
                        st.error("Provide a source and year for each custom factor.")
                        return
                    overrides[activity] = {"factor": float(factor), "source": source, "year": year}
            store.save(workspace, "factors", overrides)
            st.rerun()
        st.caption("Source entries are supplied by your team and are not independently verified. Changes recalculate the current inventory.")

    def scenario_values(reductions):
        if result.empty:
            return pd.DataFrame(columns=["scope", "emissions_kgco2e"])
        adjusted = result.copy()
        adjusted["emissions_kgco2e"] *= adjusted["activity"].map(
            lambda a: 1 - reductions.get(a, 0) / 100)
        return scope_summary(adjusted)

    def scenarios():
        show_heading("Planning", "Decarbonisation scenarios", "Model changes to individual activities against the current inventory.")
        if result.empty:
            st.info("Add activity records before modelling scenarios.")
            return
        activities_present = sorted(result["activity"].unique())
        pending_key = "scenario_load_" + workspace
        if pending_key in st.session_state:
            values = st.session_state.pop(pending_key)
            for activity in activities_present:
                st.session_state["reduce_" + workspace + "_" + activity] = int(values.get(activity, 0))
        reductions = {}
        for activity in activities_present:
            reductions[activity] = st.slider(f"{activity} reduction (%)", 0, 100, 0,
                                             key="reduce_" + workspace + "_" + activity)
        adjusted = scenario_values(reductions)
        improved = adjusted["emissions_kgco2e"].sum()
        a, b, c = st.columns(3)
        a.metric("Baseline", f"{total / 1000:,.2f} tCO₂e")
        b.metric("Scenario", f"{improved / 1000:,.2f} tCO₂e")
        c.metric("Modeled reduction", f"{(total - improved) / 1000:,.2f} tCO₂e")
        comparison = pd.concat([summary.assign(Scenario="Baseline"), adjusted.assign(Scenario="Scenario")])
        fig = px.bar(comparison, x="Scenario", y="emissions_kgco2e", color="scope",
                     color_discrete_map=SCOPE_COLORS, labels={"emissions_kgco2e": "kg CO₂e"})
        st.plotly_chart(chart_layout(fig), theme=None, width="stretch")
        if editable:
            name = st.text_input("Scenario name", placeholder="e.g. Efficiency plan")
            if st.button("Save scenario"):
                if not name.strip():
                    st.error("Enter a scenario name.")
                else:
                    saved = [s for s in data["scenarios"] if s["name"] != name.strip()]
                    saved.append({"name": name.strip(), "reductions": reductions})
                    store.save(workspace, "scenarios", saved)
                    st.rerun()
        if data["scenarios"]:
            st.subheader("Saved scenarios")
            comparison_rows = [summary.assign(Scenario="Baseline")]
            for saved in data["scenarios"]:
                values = scenario_values(saved["reductions"])
                amount = values["emissions_kgco2e"].sum()
                st.write(f"**{saved['name']}** · {amount / 1000:,.2f} tCO₂e")
                comparison_rows.append(values.assign(Scenario="Saved: " + saved["name"]))
            fig = px.bar(pd.concat(comparison_rows), x="Scenario", y="emissions_kgco2e",
                         color="scope", color_discrete_map=SCOPE_COLORS,
                         labels={"emissions_kgco2e": "kg CO₂e"})
            st.plotly_chart(chart_layout(fig), theme=None, width="stretch")
            selected = st.selectbox("Saved scenario", [s["name"] for s in data["scenarios"]])
            chosen = next(s for s in data["scenarios"] if s["name"] == selected)
            if st.button("Load scenario into sliders"):
                st.session_state[pending_key] = chosen["reductions"]
                st.rerun()
            if editable and st.button("Delete selected scenario"):
                store.save(workspace, "scenarios", [s for s in data["scenarios"] if s["name"] != selected])
                st.rerun()
            st.caption("Saved reductions are applied to the current inventory and factors.")
        st.caption("These are assumptions, not forecasts or verified reductions.")

    def reports():
        show_heading("Disclosure", "Reports & exports", "Download the current selected inventory and its supporting records.")
        st.write(f"**{profile['name']}** · {profile['period']} · {profile['boundary']}")
        st.warning("Review boundaries, exclusions and factor sources before external disclosure.")
        if result.empty:
            st.info("There is no inventory to export yet.")
            return
        report = summary.copy()
        report["tCO2e"] = report["emissions_kgco2e"] / 1000
        report.insert(0, "company", profile["name"])
        report.insert(1, "reporting_period", profile["period"])
        st.dataframe(report, hide_index=True, width="stretch")
        st.download_button("Download scope summary (CSV)", spreadsheet_csv(report),
                           "scope-summary.csv", "text/csv")
        st.download_button("Download activity and factor detail (CSV)", spreadsheet_csv(result),
                           "inventory-detail.csv", "text/csv")
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setTitle("OpenCarbon inventory summary")
        pdf.setFillColorRGB(0.09, 0.42, 0.33)
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(45, 790, "OpenCarbon | Inventory summary")
        pdf.setFillColorRGB(0.14, 0.21, 0.18)
        pdf.setFont("Helvetica", 11)
        lines = [profile["name"][:75], f"{profile['period']} | {profile['boundary']}", "",
                 f"Selected inventory: {total / 1000:,.2f} tCO2e"]
        lines += [f"{scope}: {totals[scope] / 1000:,.2f} tCO2e" if scope in totals else
                  f"{scope}: no records" for scope in SCOPE_COLORS]
        lines += ["", "Scope 2: location based. Scope 3: entered categories only.",
                  f"Illustrative factor rows: {int((result['factor_status'] == 'Illustrative').sum())}",
                  "Review factor sources and exclusions before disclosure.",
                  "See the activity detail CSV for factor provenance."]
        for i, line in enumerate(lines):
            pdf.drawString(45, 750 - i * 22, line)
        pdf.save()
        st.download_button("Download summary (PDF)", buffer.getvalue(), "inventory-summary.pdf", "application/pdf")
        st.markdown("**Method:** quantity × factor, in kg CO₂e, divided by 1,000 for tonnes. "
                    "Scope 2 is location based; Scope 3 covers entered categories only. "
                    "Refrigerants, process emissions and other unentered sources are excluded.")

    def client_review():
        show_heading("Client handover", "Inventory review", "Prepare a review for the selected company and reporting period.")
        st.write(f"**{profile['name']}** · {profile['period']} · {profile['boundary']}")
        if result.empty:
            st.warning("No activity records have been entered.")
            return
        illustrative = int((result["factor_status"] == "Illustrative").sum())
        a, b, c = st.columns(3)
        a.metric("Activity rows", len(result))
        b.metric("Illustrative rows", illustrative)
        c.metric("Scopes with records", len(totals))
        if illustrative:
            st.warning("Replace illustrative factors with appropriate sourced values where required.")
        st.caption("Coverage checks only the records entered. This review does not certify completeness or compliance.")
        checklist = [
            "Confirm the reporting period and organisational boundary",
            "Reconcile activity quantities against source documents",
            "Check factor geography, year, units and GWP basis",
            "Document omitted sources and Scope 3 categories",
            "Obtain a qualified reviewer’s sign-off before disclosure",
        ]
        for index, label in enumerate(checklist):
            st.checkbox(label, key=f"review_{workspace}_{index}")
        st.caption("Checklist selections are session-only. Record formal approval in your own review system.")

    def access():
        show_heading("Governance", "Access & activity log", "Manage workspace access and review recorded changes.")
        if not shared:
            st.info("Access controls become available when sign-in and shared storage are configured.")
        st.dataframe(pd.DataFrame(store.members(workspace)), hide_index=True, width="stretch")
        if shared and role == "owner":
            with st.form("member_form"):
                email = st.text_input("Verified account email")
                member_role = st.selectbox("Role", ["editor", "viewer"])
                submit = st.form_submit_button("Save member")
            if submit:
                email = email.strip().lower()
                if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                    st.error("Enter a valid email address.")
                else:
                    try:
                        store.set_member(workspace, email, member_role)
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
            others = [m["email"] for m in store.members(workspace) if m["role"] != "owner"]
            if others:
                remove = st.selectbox("Member to remove", others)
                if st.button("Remove access"):
                    store.remove_member(workspace, remove)
                    st.rerun()
        st.subheader("Recent changes")
        st.dataframe(pd.DataFrame(store.history(workspace)), hide_index=True, width="stretch")

    def waste():
        show_heading("Circular economy", "Waste treatment explorer",
                     "Explore treatment pathways and diversion using illustrative factors.")
        st.caption("This separate calculator does not change the corporate inventory.")
        start = pd.DataFrame([{"material": "Organic", "pathway": "Composting", "tonnes": 0.0}])
        edited = st.data_editor(start, num_rows="dynamic", width="stretch",
                                column_config={
                                    "material": st.column_config.SelectboxColumn(options=list(WASTE_FACTORS)),
                                    "pathway": st.column_config.SelectboxColumn(
                                        options=["Landfill", "Recycling", "Composting", "Incineration"]),
                                    "tonnes": st.column_config.NumberColumn(min_value=0)})
        try:
            out = pd.DataFrame(calculate_waste(edited.to_dict("records")))
            if out.empty:
                return
            quantity = out["tonnes"].sum()
            diverted = out.loc[out.pathway != "Landfill", "tonnes"].sum()
            a, b, c = st.columns(3)
            a.metric("Waste", f"{quantity:,.2f} t")
            b.metric("Landfill diversion", f"{diverted / quantity:.1%}" if quantity else "—")
            c.metric("Treatment emissions", f"{out.emissions_t.sum():,.2f} tCO₂e")
            if quantity:
                fig = px.bar(out, x="pathway", y="tonnes", color="material")
                st.plotly_chart(chart_layout(fig), theme=None, width="stretch")
            st.download_button("Export waste calculation", out.to_csv(index=False), "waste.csv", "text/csv")
        except (ValueError, TypeError, KeyError) as exc:
            st.error(str(exc))
        st.caption("Only supported material and pathway pairs can be calculated. Avoided emissions are not deducted.")

    def product():
        show_heading("Product accounting", "Tile footprint explorer",
                     "Compare two illustrative cradle-to-gate tile models using an equal functional unit.")
        st.caption("Example product model · inputs are assumptions, not supplier data.")
        a, b = st.columns(2)
        batch = a.number_input("Tiles per batch", min_value=1, value=10000, step=500)
        recycled = b.slider("Recycled polymer content (%)", 0, 100, 65)
        conventional = product_footprint({"Clay body": (18000, .72), "Glaze": (1200, 1.6)},
                                         21000, .716, 15000, 22000, .12, batch)
        composite = product_footprint({"Polymer": (7000, .35 * (1 - recycled / 100) + .12),
                                      "Mineral filler": (11000, .42), "Binder": (2200, 1.8)},
                                     16000, .716, 10000, 18000, .12, batch)
        a, b = st.columns(2)
        a.metric("Conventional", f"{conventional['kg_per_tile']:.2f} kg CO₂e/tile")
        b.metric("Waste-derived", f"{composite['kg_per_tile']:.2f} kg CO₂e/tile")
        parts = []
        for name, item in [("Conventional", conventional), ("Waste-derived", composite)]:
            for stage, amount in [("Materials", sum(item["materials"].values())),
                                  ("Manufacturing", item["manufacturing_kg"]),
                                  ("Transport", item["transport_kg"])]:
                parts.append({"Product": name, "Stage": stage, "kg CO₂e per tile": amount / batch})
        fig = px.bar(pd.DataFrame(parts), x="Product", y="kg CO₂e per tile", color="Stage")
        st.plotly_chart(chart_layout(fig), theme=None, width="stretch")
        st.caption("Assumes equivalent tile performance and service life. Use and end of life are excluded.")

    pages = {
        "Workspace": [
            st.Page(overview, title="Overview", icon=":material/dashboard:", default=True),
            st.Page(settings, title="Company settings", icon=":material/business:"),
            st.Page(activities, title="Activity records", icon=":material/upload_file:"),
        ],
        "Analysis": [
            st.Page(inventory, title="Corporate inventory", icon=":material/bar_chart:"),
            st.Page(scenarios, title="Scenarios", icon=":material/tune:"),
            st.Page(waste, title="Waste explorer", icon=":material/recycling:"),
            st.Page(product, title="Product explorer", icon=":material/inventory_2:"),
        ],
        "Governance": [
            st.Page(factors, title="Emission factors", icon=":material/fact_check:"),
            st.Page(reports, title="Reports & exports", icon=":material/download:"),
            st.Page(client_review, title="Client review checklist", icon=":material/checklist:"),
            st.Page(access, title="Access & activity log", icon=":material/manage_accounts:"),
        ],
    }
    st.navigation(pages).run()
