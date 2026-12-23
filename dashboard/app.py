from pathlib import Path
import sys
from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.carbon_calculator import FACTORS
from src.product_footprint import product_footprint
from src.waste_accounting import calculate_waste
from src.inventory import ACTIVITY_SPECS, calculate_inventory

CHART_COLORS = ["#176B55", "#D39A35", "#52769A", "#8A6A91", "#87994A"]
SCOPE_COLORS = {"Scope 1": CHART_COLORS[0], "Scope 2": CHART_COLORS[1], "Scope 3 · selected": CHART_COLORS[2]}
STAGE_COLORS = {"Materials": CHART_COLORS[0], "Manufacturing": CHART_COLORS[1], "Transport": CHART_COLORS[2]}
WASTE_PATH_COLORS = {"Recycling": CHART_COLORS[0], "Composting": CHART_COLORS[1], "Landfill": "#68747D", "Incineration": "#A94C43"}
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = CHART_COLORS

st.set_page_config(page_title="OpenCarbon", page_icon="🌿", layout="wide")
st.markdown("""<style>
.stApp{background:#f5f7f2;color:#24352d}.block-container{max-width:1440px;padding-top:1.5rem;padding-bottom:2.5rem}
.hero{padding:clamp(20px,3vw,34px);border-radius:18px;background:linear-gradient(120deg,#153e35,#26735a);color:white;margin-bottom:18px;overflow-wrap:anywhere}
.hero h1{font-size:clamp(25px,3vw,38px);line-height:1.13;margin:8px 0 0}.hero p{font-size:clamp(14px,1.5vw,16px);line-height:1.5;color:#d5e9dc;margin:8px 0 0}
[data-testid="stMetric"]{background:white;padding:clamp(10px,1.5vw,16px);border-radius:14px;border:1px solid #e2e9df;min-width:0}
[data-testid="stMetricValue"]{font-size:clamp(20px,2vw,30px);overflow-wrap:anywhere;color:#24352d}
[data-testid="stMetricLabel"],[data-testid="stMetricDelta"]{color:#52665a}
[data-testid="stPlotlyChart"]{background:#fff;border-radius:14px;padding:8px;border:1px solid #e2e9df;color:#24352d}
@media(max-width:760px){[data-testid="stHorizontalBlock"]{gap:.65rem}.hero{padding:20px}}
</style>""", unsafe_allow_html=True)

months = pd.date_range("2025-01-01", periods=12, freq="MS")
activity = pd.DataFrame({
    "month": months.strftime("%b"), "electricity_kwh": [142000,138000,151000,149000,157000,161000,164000,158000,153000,147000,143000,155000],
    "diesel_l": [4200,3900,4400,4100,4500,4700,4800,4600,4300,4200,4000,4500],
    "lpg_kg": [720,690,740,710,760,780,800,770,750,730,700,760],
})
business_profiles = {
    "TileWorks Manufacturing": {"electricity": 1.0, "diesel": 1.0, "lpg": 1.0, "scope3": 186400, "waste": 1.0},
    "GreenLeaf Foods": {"electricity": .62, "diesel": .42, "lpg": 2.0, "scope3": 112000, "waste": .72},
    "SwiftRoute Logistics": {"electricity": .18, "diesel": 3.2, "lpg": .08, "scope3": 245000, "waste": .12},
}
st.sidebar.markdown("# 🌿 OpenCarbon")
st.sidebar.caption("Carbon accounting & circular economy intelligence")
business = st.sidebar.selectbox("Business profile", [*business_profiles, "My company profile"])
profile = business_profiles.get(business, {"electricity": 0, "diesel": 0, "lpg": 0, "scope3": 0, "waste": 0})
if business == "My company profile":
    activity = pd.DataFrame({"month": [], "electricity_kwh": [], "diesel_l": [], "lpg_kg": []})
else:
    activity["electricity_kwh"] = (activity["electricity_kwh"] * profile["electricity"]).round().astype(int)
    activity["diesel_l"] = (activity["diesel_l"] * profile["diesel"]).round().astype(int)
    activity["lpg_kg"] = (activity["lpg_kg"] * profile["lpg"]).round().astype(int)
page = st.sidebar.radio("Navigate", ["Overview", "Company Profile & Activity Data", "Corporate Carbon Footprint", "Scope 1", "Scope 2", "Scope 3", "Waste & Circular Economy", "Product Carbon Footprint", "Decarbonisation Scenarios", "Reports & Methodology"])
st.sidebar.divider()
if business == "My company profile" and st.session_state.get("custom_inventory") is not None:
    st.sidebar.success("USER DATA · factors still provisional")
else:
    st.sidebar.warning("DEMO DATA · synthetic company and provisional factors")

custom_inventory = st.session_state.get("custom_inventory") if business == "My company profile" else None
if custom_inventory is not None:
    period_activity=custom_inventory.pivot_table(index="period",columns="activity",values="quantity",aggfunc="sum",fill_value=0).reset_index()
    activity=pd.DataFrame({"month":period_activity["period"].astype(str)})
    activity["electricity_kwh"]=period_activity.get("Electricity",0)
    activity["diesel_l"]=period_activity.get("Diesel",0)
    activity["lpg_kg"]=period_activity.get("LPG",0)
if custom_inventory is not None:
    grouped = custom_inventory.groupby("scope")["emissions_kgco2e"].sum()
    scope1_fuel = float(grouped.get("Scope 1", 0))
    scope2 = float(grouped.get("Scope 2", 0))
    scope3 = float(grouped.get("Scope 3", 0))
elif business == "My company profile":
    scope1_fuel = scope2 = scope3 = 0.0
else:
    scope1_fuel = (activity.diesel_l.sum()*FACTORS["Diesel"].value + activity.lpg_kg.sum()*FACTORS["LPG"].value)
    scope2 = activity.electricity_kwh.sum()*FACTORS["Electricity"].value
    scope3 = profile["scope3"]
total_kg = scope1_fuel + scope2 + scope3

def hero(kicker, title, description):
    st.markdown(f'<div class="hero"><div style="letter-spacing:.14em;font-weight:700;font-size:11px">{kicker}</div><h1>{title}</h1><p>{description}</p></div>', unsafe_allow_html=True)

if page == "Company Profile & Activity Data":
    hero("YOUR BUSINESS DATA", "Set up a company and enter activities", "Create an organisation profile, add activity amounts, and calculate a selected Scope 1–3 inventory.")
    st.info("This is a starter intake workflow. User-entered activity is calculated with provisional factors. The profile currently lives in this browser session; it is not yet saved to shared cloud storage.")
    saved_profile = st.session_state.get("custom_profile", {})
    with st.form("company_profile_form"):
        st.subheader("Company profile")
        c1,c2=st.columns(2)
        org=c1.text_input("Organisation name",value=saved_profile.get("name", ""),placeholder="Example: ABC Manufacturing Pvt Ltd")
        sector=c2.selectbox("Business sector",["Manufacturing","Food & agriculture","Transport & logistics","Construction","Retail & services","Education","Other"],index=0)
        c3,c4,c5=st.columns(3)
        country=c3.text_input("Country",value=saved_profile.get("country","India"))
        period=c4.text_input("Reporting period",value=saved_profile.get("period","FY 2025"),help="For example, FY 2025 or Jan–Dec 2025")
        boundary=c5.selectbox("Organisational boundary",["Operational control","Financial control","Equity share"],index=0)
        save_profile=st.form_submit_button("Save company profile",type="primary")
    if save_profile:
        if not org.strip(): st.error("Enter an organisation name to save this profile.")
        else:
            st.session_state["custom_profile"]={"name":org.strip(),"sector":sector,"country":country.strip(),"period":period.strip(),"boundary":boundary}
            st.success("Company profile saved for this browser session.")
    st.divider()
    st.subheader("Activity data")
    st.markdown("Add one row per activity and period. Quantities must use the unit shown in the template. You can start with the editable table or upload a CSV using the same columns.")
    template=pd.DataFrame([{"period":"2025-01","activity":"Electricity","quantity":0,"unit":"kWh"},{"period":"2025-01","activity":"Diesel","quantity":0,"unit":"litre"},{"period":"2025-01","activity":"LPG","quantity":0,"unit":"kg"},{"period":"2025-01","activity":"Purchased goods","quantity":0,"unit":"kg"}])
    template_csv=template.to_csv(index=False).encode()
    st.download_button("Download activity CSV template",template_csv,"opencarbon_activity_template.csv","text/csv")
    uploaded=st.file_uploader("Upload your activity CSV",type="csv",key="company_activity_upload")
    if uploaded:
        try: input_frame=pd.read_csv(uploaded); st.caption("Uploaded CSV is being used for this calculation.")
        except Exception as e: input_frame=template; st.error(f"CSV could not be read: {e}")
    else:
        input_frame=st.data_editor(template,num_rows="dynamic",use_container_width=True,column_config={"period":st.column_config.TextColumn("Period / month"),"activity":st.column_config.SelectboxColumn("Activity",options=list(ACTIVITY_SPECS)),"quantity":st.column_config.NumberColumn("Quantity",min_value=0),"unit":st.column_config.TextColumn("Unit")},key="company_activity_editor")
    if st.button("Calculate company inventory",type="primary"):
        try:
            calculated=calculate_inventory(input_frame)
            st.session_state["custom_inventory"]=calculated
            st.session_state["custom_profile"]={**st.session_state.get("custom_profile",{}),"name":st.session_state.get("custom_profile",{}).get("name",org if 'org' in locals() else "My company")}
            st.success("Inventory calculated. Select ‘My company profile’ in the sidebar to use these totals in Overview and scenario modelling.")
        except Exception as e: st.error(str(e))
    if st.session_state.get("custom_inventory") is not None:
        result=st.session_state["custom_inventory"]
        st.subheader("Calculated results · kg CO₂e")
        summary=result.groupby(["scope","category"],as_index=False)["emissions_kgco2e"].sum()
        st.dataframe(summary,use_container_width=True,hide_index=True)
        st.metric("Total selected inventory",f"{result.emissions_kgco2e.sum()/1000:,.2f} tCO₂e")
        st.download_button("Download calculated activity and emissions CSV",result.to_csv(index=False).encode(),"opencarbon_calculated_inventory.csv","text/csv")
elif page == "Overview":
    hero("OPEN CARBON · INDIA DEMO", "Measure what matters. Make circularity visible.", "A transparent carbon and circular economy workspace for manufacturing teams.")
    if business == "My company profile":
        company=st.session_state.get("custom_profile",{}).get("name","My company")
        st.caption(f"USER DATA · {company} · {st.session_state.get('custom_profile',{}).get('period','Reporting period not set')} · factors provisional")
    else:
        st.caption(f"DEMO DATA · Fictional business: {business} · Reporting period: FY 2025 · change business from the sidebar")
    a,b,c,d=st.columns(4)
    a.metric("Inventory emissions", f"{total_kg/1000:,.1f} tCO₂e", "Scopes 1–3 selected")
    b.metric("Scope 1", f"{scope1_fuel/1000:,.1f} tCO₂e")
    c.metric("Scope 2", f"{scope2/1000:,.1f} tCO₂e")
    d.metric("Scope 3 selected", f"{scope3/1000:,.1f} tCO₂e")
    left,right=st.columns([1.15,.85])
    with left:
        st.subheader("Where emissions sit")
        s=pd.DataFrame({"Scope":["Scope 1","Scope 2","Scope 3 · selected"],"tCO₂e":[scope1_fuel/1000,scope2/1000,scope3/1000]})
        scope_fig=px.bar(s,x="Scope",y="tCO₂e",color="Scope",color_discrete_map=SCOPE_COLORS,template="plotly_white")
        scope_fig.update_layout(showlegend=False,margin=dict(l=12,r=12,t=16,b=12))
        st.plotly_chart(scope_fig,use_container_width=True,theme=None)
    with right:
        st.subheader("Circularity snapshot")
        st.metric("Waste routed to recovery", "68%", "synthetic treatment records")
        st.progress(.68)
        st.caption("Diversion indicator is separate from inventory emissions. No avoided emissions are subtracted.")
    st.subheader("Product comparison · cradle to gate")
    st.info("The demo models equivalent 30 × 30 cm tiles with assumed equal service life. Adjust assumptions in Product Carbon Footprint.")
elif page in ("Corporate Carbon Footprint","Scope 1","Scope 2","Scope 3"):
    hero("INVENTORY WORKSPACE", page, "Enter annual activity or upload a CSV. The example values are synthetic and factors are provisional.")
    uploaded=st.file_uploader("Upload activity CSV",type="csv")
    if uploaded:
        try:
            imported=pd.read_csv(uploaded); st.dataframe(imported,use_container_width=True)
            st.success("CSV loaded. Expected fields depend on module; validate units before using results.")
        except Exception as e: st.error(f"Could not read CSV: {e}")
    if page in ("Corporate Carbon Footprint","Scope 1"):
        st.subheader("Scope 1 · direct fuel combustion")
        if custom_inventory is not None:
            st.metric("Scope 1 from company activity data",f"{scope1_fuel/1000:,.2f} tCO₂e")
            st.caption("Calculated from the saved activity table. Edit records on Company Profile & Activity Data.")
        else:
            x,y,z=st.columns(3)
            diesel=x.number_input("Diesel (litres/year)",min_value=0,value=int(activity.diesel_l.sum()),step=100)
            petrol=y.number_input("Petrol (litres/year)",min_value=0,value=0,step=100)
            lpg=z.number_input("LPG (kg/year)",min_value=0,value=int(activity.lpg_kg.sum()),step=50)
            calc=(diesel*FACTORS["Diesel"].value+petrol*FACTORS["Petrol"].value+lpg*FACTORS["LPG"].value)/1000
            st.metric("Scope 1 emissions",f"{calc:,.2f} tCO₂e")
    if page in ("Corporate Carbon Footprint","Scope 2"):
        st.subheader("Scope 2 · purchased electricity")
        if custom_inventory is not None:
            st.metric("Location-based Scope 2 from company activity data",f"{scope2/1000:,.2f} tCO₂e")
            st.caption("Calculated from the saved activity table. Edit records on Company Profile & Activity Data.")
        else:
            x,y=st.columns(2); region=x.selectbox("Grid factor geography",["India · national demo factor","Custom factor"])
            factor=y.number_input("kg CO₂e/kWh",min_value=0.0,value=FACTORS["Electricity"].value,step=.01,format="%.3f")
            kwh=st.number_input("Electricity (kWh/year)",min_value=0,value=int(activity.electricity_kwh.sum()),step=1000)
            st.metric("Location-based Scope 2",f"{kwh*factor/1000:,.2f} tCO₂e")
        st.caption("Market-based results are not calculated. Factor is provisional, not a verified CEA factor.")
    if page in ("Corporate Carbon Footprint","Scope 3"):
        st.subheader("Scope 3 · selected categories")
        if custom_inventory is not None:
            df=custom_inventory.loc[custom_inventory.scope=="Scope 3",["category","activity","quantity","unit","emissions_kgco2e"]].rename(columns={"category":"Category","activity":"Activity","quantity":"Quantity","unit":"Unit","emissions_kgco2e":"Emissions (kg CO₂e)"})
        else:
            entries=[("Purchased goods · category 1",120000,"kg CO₂e"),("Upstream transport · category 4",18000,"kg CO₂e"),("Business travel · category 6",5600,"kg CO₂e"),("Employee commuting · category 7",24000,"kg CO₂e"),("Downstream transport · category 9",13000,"kg CO₂e"),("End of life · category 12",5900,"kg CO₂e")]
            df=pd.DataFrame(entries,columns=["Category","Emissions","Unit"])
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.caption("Categories shown are selected prototype inputs. Unimplemented categories are excluded, not treated as zero.")
    st.subheader("Monthly activity profile")
    # Separate native units into aligned panels with explicit horizontal titles.
    monthly_fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.13,
        subplot_titles=("Electricity · kWh", "Diesel · litres", "LPG · kg"),
    )
    for row, (column, color) in enumerate([
        ("electricity_kwh", "#23866b"), ("diesel_l", "#d39a46"), ("lpg_kg", "#6585c5")
    ], start=1):
        monthly_fig.add_trace(
            go.Scatter(x=activity["month"], y=activity[column], mode="lines+markers",
                       line=dict(color=CHART_COLORS[row - 1], width=3), marker=dict(size=7, color=CHART_COLORS[row - 1]),
                       hovertemplate="%{x}: %{y:,.0f}<extra></extra>"),
            row=row, col=1,
        )
    monthly_fig.update_layout(
        template="plotly_white", height=570, showlegend=False,
        margin=dict(l=22, r=22, t=38, b=18),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        font=dict(family="Arial, sans-serif", color="#26342d", size=12),
    )
    monthly_fig.update_annotations(font_size=13, font_color="#26342d", x=0.01, xanchor="left")
    monthly_fig.update_yaxes(showgrid=True, gridcolor="#e8eee9", zeroline=False, title_text="")
    monthly_fig.update_xaxes(showgrid=False, title_text="")
    st.plotly_chart(monthly_fig,use_container_width=True,theme=None)
elif page == "Waste & Circular Economy":
    hero("MATERIAL FLOWS", "Waste & circular economy", "Track treatment pathways and keep treatment emissions distinct from avoided virgin production.")
    default=pd.DataFrame([{"material":"Organic","pathway":"Composting","tonnes":18},{"material":"Paper & cardboard","pathway":"Recycling","tonnes":12},{"material":"Plastic","pathway":"Recycling","tonnes":9},{"material":"Metals","pathway":"Recycling","tonnes":4},{"material":"C&D waste","pathway":"Landfill","tonnes":8},{"material":"Other MSW","pathway":"Landfill","tonnes":11}])
    edited=st.data_editor(default,num_rows="dynamic",use_container_width=True, column_config={"material":st.column_config.SelectboxColumn(options=list(__import__('src.waste_accounting',fromlist=['WASTE_FACTORS']).WASTE_FACTORS)),"pathway":st.column_config.SelectboxColumn(options=["Landfill","Recycling","Composting","Incineration"]),"tonnes":st.column_config.NumberColumn(min_value=0)})
    try:
        rows=calculate_waste(edited.to_dict("records")); out=pd.DataFrame(rows); total=out.tonnes.sum(); rec=out.loc[out.pathway=="Recycling","tonnes"].sum(); landfill=out.loc[out.pathway=="Landfill","tonnes"].sum()
        a,b,c=st.columns(3); a.metric("Waste generated",f"{total:.1f} t"); b.metric("Recycling rate",f"{rec/total:.0%}" if total else "—"); c.metric("Landfill diversion",f"{1-landfill/total:.0%}" if total else "—")
        st.metric("Treatment emissions",f"{out.emissions_t.sum():.2f} tCO₂e")
        col1,col2=st.columns(2); col1.plotly_chart(px.pie(out,names="material",values="tonnes",hole=.55,template="plotly_white",title="Waste composition",color_discrete_sequence=CHART_COLORS),use_container_width=True,theme=None); col2.plotly_chart(px.bar(out,x="pathway",y="tonnes",color="pathway",color_discrete_map=WASTE_PATH_COLORS,template="plotly_white",title="Treatment distribution"),use_container_width=True,theme=None)
        st.caption("Illustrative treatment factors. Treatment emissions are shown independently; no avoided emissions are deducted from the inventory.")
    except Exception as e: st.error(str(e))
elif page == "Product Carbon Footprint":
    hero("CRADLE TO GATE", "Compare two tiles, on equal terms", "Equivalent 30 × 30 cm functional unit · equal performance and service life assumed for this demonstration.")
    with st.expander("Edit demonstration assumptions",expanded=True):
        c1,c2=st.columns(2)
        batch=c1.number_input("Tiles per batch",min_value=1,value=10000,step=500)
        recycled=c2.slider("Recycled polymer content in composite (%)",0,100,65)
    conventional=product_footprint({"Clay body":(18000,0.72),"Glaze":(1200,1.6)},21000,FACTORS["Electricity"].value,15000,22000,.12,batch)
    composite=product_footprint({"Recycled polymer · cut-off allocation":(7000,.35*(1-recycled/100)+.12),"Mineral filler":(11000,.42),"Binder":(2200,1.8)},16000,FACTORS["Electricity"].value,10000,18000,.12,batch)
    a,b=st.columns(2); a.metric("Conventional · kg CO₂e/tile",f"{conventional['kg_per_tile']:.2f}"); b.metric("Waste-derived · kg CO₂e/tile",f"{composite['kg_per_tile']:.2f}")
    difference=(conventional["kg_per_tile"]-composite["kg_per_tile"])/conventional["kg_per_tile"]*100
    st.metric("Difference in this model",f"{difference:+.1f}%",help="Positive means the composite estimate is lower. Not a verified product claim.")
    parts=pd.DataFrame([{"Product":"Conventional","Stage":"Materials","kg CO₂e":sum(conventional["materials"].values())},{"Product":"Conventional","Stage":"Manufacturing","kg CO₂e":conventional["manufacturing_kg"]},{"Product":"Conventional","Stage":"Transport","kg CO₂e":conventional["transport_kg"]},{"Product":"Waste-derived","Stage":"Materials","kg CO₂e":sum(composite["materials"].values())},{"Product":"Waste-derived","Stage":"Manufacturing","kg CO₂e":composite["manufacturing_kg"]},{"Product":"Waste-derived","Stage":"Transport","kg CO₂e":composite["transport_kg"]}])
    st.plotly_chart(px.bar(parts,x="Product",y="kg CO₂e",color="Stage",color_discrete_map=STAGE_COLORS,barmode="stack",template="plotly_white"),use_container_width=True,theme=None)
    st.caption("All material factors are illustrative. Recycled polymer uses a provisional cut-off style allocation and retains collection/reprocessing burden. Cradle-to-gate boundary excludes use and end of life.")
elif page == "Decarbonisation Scenarios":
    hero("WHAT-IF MODELLING", "Model a lower carbon operating year", "Change activity inputs and see inventory emissions move. Avoided-emissions claims remain outside this inventory.")
    elec=st.slider("Electricity reduction (%)",0,60,20); diesel=st.slider("Diesel reduction (%)",0,60,15); virgin=st.slider("Purchased goods reduction (%)",0,60,25)
    baseline={"Scope 1":scope1_fuel/1000,"Scope 2":scope2/1000,"Scope 3 selected":scope3/1000}
    improved={"Scope 1":baseline["Scope 1"]*(1-diesel/100),"Scope 2":baseline["Scope 2"]*(1-elec/100),"Scope 3 selected":baseline["Scope 3 selected"]*(1-virgin/100)}
    comp=pd.DataFrame([{"Scenario":name,"Scope":scope,"tCO₂e":val} for name,values in [("Baseline",baseline),("Improved",improved)] for scope,val in values.items()])
    saved=sum(baseline.values())-sum(improved.values()); x,y=st.columns(2); x.metric("Baseline",f"{sum(baseline.values()):,.1f} tCO₂e"); y.metric("Improved",f"{sum(improved.values()):,.1f} tCO₂e",f"−{saved:,.1f} tCO₂e · {saved/sum(baseline.values()):.1%}")
    st.plotly_chart(px.bar(comp,x="Scenario",y="tCO₂e",color="Scope",color_discrete_map=SCOPE_COLORS,barmode="stack",template="plotly_white"),use_container_width=True,theme=None)
    st.caption("Scenario reductions are user-set assumptions, not forecasts or verified reductions. Waste recovery benefit is not netted against inventory.")
else:
    hero("TRANSPARENT BY DESIGN", "Reports & methodology", "Export the demo activity and a concise carbon report; review every factor and boundary before real-world use.")
    st.subheader("Factor register · provisional demonstration values")
    st.dataframe(pd.DataFrame([{"ID":f.factor_id,"Activity":f.activity,"Factor":f.value,"Unit":f.unit,"Geography":f.geography,"Year":f.year,"Status":f.status,"Source":f.source} for f in FACTORS.values()]),use_container_width=True,hide_index=True)
    st.markdown("**Boundary:** one fictional manufacturing facility, operational control assumption, FY 2025. Scope 1 fuel combustion; location-based Scope 2 electricity; selected Scope 3 categories only. Biogenic emissions, refrigerants, process emissions and unimplemented Scope 3 categories are excluded.")
    st.markdown("**Method:** activity data × emission factor, calculated in kg CO₂e then converted to tCO₂e. GWP basis and factor versions need verification before formal reporting. The factor values are provisional illustrations and are not claimed as official CEA or government values.")
    st.markdown("**Data quality:** all activity data are synthetic. Waste and product factors are illustrative. Product comparison assumes equivalent performance and service life; no comparative claim is substantiated.")
    csv=activity.to_csv(index=False).encode(); st.download_button("Download sample activity CSV",csv,"opencarbon_demo_activity.csv","text/csv")
    report=pd.DataFrame([{"Scope":"Scope 1","tCO2e":scope1_fuel/1000},{"Scope":"Scope 2","tCO2e":scope2/1000},{"Scope":"Scope 3 selected","tCO2e":scope3/1000},{"Scope":"Total selected inventory","tCO2e":total_kg/1000}])
    st.download_button("Download sample carbon report (CSV)",report.to_csv(index=False).encode(),"opencarbon_sample_report.csv","text/csv")
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        import io
        buf=io.BytesIO(); pdf=canvas.Canvas(buf,pagesize=letter); pdf.setTitle("OpenCarbon Sample Carbon Report")
        pdf.setFont("Helvetica-Bold",20); pdf.drawString(48,740,"OpenCarbon | Sample carbon report")
        pdf.setFont("Helvetica",10); lines=["Fictional flooring tile manufacturer · India · FY 2025","DEMO DATA — synthetic activity and provisional illustrative factors","Boundary: one facility; selected Scope 1, location-based Scope 2, selected Scope 3.","",f"Total selected inventory: {total_kg/1000:,.2f} tCO2e",f"Scope 1: {scope1_fuel/1000:,.2f} tCO2e",f"Scope 2: {scope2/1000:,.2f} tCO2e",f"Scope 3 selected: {scope3/1000:,.2f} tCO2e","","Method: activity data × factor; kg CO2e converted to tonnes.","Factor values are provisional and require source/year/GWP verification.","Exclusions: other Scope 3 categories, refrigerants and process emissions.","This demonstration report is not suitable for external disclosure."]
        yy=705
        for line in lines:
            pdf.drawString(48,yy,line); yy-=22
        pdf.save(); st.download_button("Download sample carbon report (PDF)",buf.getvalue(),"opencarbon_sample_report.pdf","application/pdf")
    except ImportError: st.info("Install reportlab to enable the PDF report download.")
