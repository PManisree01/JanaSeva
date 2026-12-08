import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timezone
from pathlib import Path
import io, os, json

from core.db import init_db, create_complaint, get_complaints, update_status, get_metrics
from core.engine import analyse_complaint, make_acknowledgement, LANGUAGES, risk_sla_hours
from core.geo import geocode_address

st.set_page_config(page_title="CivicAI | Public Grievance Intelligence", page_icon="🏛️", layout="wide")

# ---------- Visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp {
 background:
 radial-gradient(ellipse at 8% 0%, rgba(93, 154, 255, .16), transparent 32%),
 radial-gradient(ellipse at 94% 8%, rgba(32, 196, 166, .12), transparent 30%),
 linear-gradient(135deg, #f5f8ff 0%, #f8fbff 48%, #f4fbf8 100%);
}
.block-container { padding-top: 1.4rem; max-width: 1440px; }
.hero {
 padding: 28px 32px; border-radius: 24px; color: white;
 background: linear-gradient(115deg, #101d3b 0%, #183c69 52%, #147d83 100%);
 box-shadow: 0 18px 45px rgba(19, 46, 83, .18); margin-bottom: 22px;
 position: relative; overflow: hidden;
}
.hero:after { content:""; position:absolute; width:280px;height:280px;border:1px solid rgba(255,255,255,.15);
 border-radius:50%; right:-55px; top:-130px; box-shadow:0 0 0 28px rgba(255,255,255,.035),0 0 0 58px rgba(255,255,255,.025); }
.hero h1 { font-family:Manrope,sans-serif; font-size:2.35rem; margin:0; letter-spacing:-1px; }
.hero p { color:#d6e6fa; margin:.45rem 0 0; font-size:1rem; }
.eyebrow { text-transform:uppercase; letter-spacing:2px; font-size:.72rem; font-weight:800; color:#82e4d0; }
.panel {
 background:rgba(255,255,255,.86); border:1px solid rgba(194,208,230,.7);
 border-radius:18px; padding:18px 20px; box-shadow:0 8px 26px rgba(34,61,98,.055);
}
.metric { background:rgba(255,255,255,.9); border:1px solid #e1e9f4; border-radius:16px; padding:17px 18px; }
.metric .label { color:#62728b; font-size:.82rem; font-weight:600; }
.metric .value { font-family:Manrope,sans-serif; font-size:1.9rem; color:#132542; font-weight:800; }
.pill { display:inline-block; padding:4px 10px; border-radius:99px; font-size:.75rem; font-weight:800; }
div[data-testid="stMetric"] { background:rgba(255,255,255,.82); padding:15px; border:1px solid #e1e9f4; border-radius:15px; }
.stButton>button { border-radius:11px; font-weight:700; }
h1,h2,h3 { font-family:Manrope,sans-serif !important; color:#132542; }
div[data-testid="stTabs"] button { font-weight:700; }
.small-muted { color:#6b7b91; font-size:.82rem; }
</style>
""", unsafe_allow_html=True)

init_db()

st.markdown("""
<div class="hero">
 <div class="eyebrow">PS-17 · Citizen Grievance Classification & Smart Routing</div>
 <h1>🏛️ CivicAI</h1>
 <p>Multilingual public-service intelligence · Understand complaints · Prioritise risk · Route responsibly</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🧭 CivicAI")
    st.caption("PS-17 · Hackathon prototype")
    page = st.radio("Navigate", ["Citizen Portal", "Officer Dashboard", "Live Local Context", "Model & Evaluation", "About & Limitations"])
    st.divider()
    st.markdown("**Prototype environment**")
    st.caption("Local SQLite · CPU-friendly · No paid cloud required")
    st.caption("Data is stored on this computer in `civicai.db`.")

if page == "Citizen Portal":
    st.markdown("## Submit a grievance")
    st.write("Choose the easiest way to explain the issue. You can type, record a voice message, or attach evidence.")
    c1, c2 = st.columns([1.15, .85], gap="large")
    with c1:
        with st.container(border=True):
            citizen_name = st.text_input("Your name (optional)", placeholder="Name")
            contact = st.text_input("Contact number / email (optional)", placeholder="For private follow-up only")
            language = st.selectbox("Preferred language", list(LANGUAGES.keys()), index=0)
            mode = st.radio("How would you like to report?", ["Text", "Voice message", "Text + voice"], horizontal=True)
            complaint_text = ""
            audio_bytes = None
            if mode in ("Text", "Text + voice"):
                complaint_text = st.text_area("Describe the problem", height=130,
                    placeholder="Example: There is a large pothole near the government hospital entrance.")
            if mode in ("Voice message", "Text + voice"):
                st.info("Record a voice message in your language. If the optional local speech model is installed, CivicAI can transcribe it. Otherwise, enter a transcript below so the complaint can still be processed.")
                audio = st.audio_input("Record your complaint")
                if audio:
                    audio_bytes = audio.getvalue()
                transcript = st.text_area("Speech transcript (if available)", height=90,
                    placeholder="Enter the words spoken in the recording, if automatic transcription is unavailable.")
                if transcript.strip():
                    complaint_text = (complaint_text + "\n" + transcript).strip()
            evidence = st.file_uploader("Attach photo or video evidence (optional)", type=["png","jpg","jpeg","webp","mp4","mov"])
            st.caption("Do not upload private documents or images containing sensitive personal information.")
    with c2:
        with st.container(border=True):
            st.markdown("### 📍 Where is the issue?")
            area = st.text_input("Address / area / landmark", placeholder="e.g. Nandikotkur Road, near bus stop")
            if st.button("📍 Find real map coordinates", use_container_width=True):
                if not area.strip():
                    st.warning("Enter an address or landmark first.")
                else:
                    search_address = area.strip()
                    if "kurnool" not in search_address.lower():
                        search_address += ", Kurnool, Andhra Pradesh, India"
                    with st.spinner("Looking up this address on OpenStreetMap…"):
                        found = geocode_address(search_address)
                    if found:
                        st.session_state["geo_lat"] = found["lat"]
                        st.session_state["geo_lon"] = found["lon"]
                        st.session_state["geo_display"] = found["display_name"]
                        st.success("Location found. Verify the pin/address before submitting.")
                    else:
                        st.error("No matching location found. Try a more specific landmark or enter coordinates manually.")
            if st.session_state.get("geo_display"):
                st.caption("Matched map location: " + st.session_state["geo_display"])
            colx, coly = st.columns(2)
            lat = colx.number_input("Latitude (optional)", value=float(st.session_state.get("geo_lat", 0.0)), format="%.6f")
            lon = coly.number_input("Longitude (optional)", value=float(st.session_state.get("geo_lon", 0.0)), format="%.6f")
            st.caption("Map geocoding: OpenStreetMap Nominatim. Results are approximate; citizens must verify the location. © OpenStreetMap contributors.")
            st.markdown("### What happens next?")
            st.markdown("""
            - AI suggests department and sub-category.
            - Risk level and reason are displayed.
            - Similar existing complaints are checked.
            - Acknowledgement and tracking ID are generated.
            """)
            st.warning("For immediate danger, contact the relevant local emergency service directly. CivicAI is not an emergency-response service.")
    if st.button("Analyse and register grievance", type="primary", use_container_width=True):
        if not complaint_text.strip() and not audio_bytes:
            st.error("Please enter complaint text or record a voice message.")
        elif not complaint_text.strip():
            st.error("Audio was received, but no transcript is available. Install the optional speech model or enter the transcript to continue.")
        else:
            result = analyse_complaint(complaint_text, language)
            existing = get_complaints()
            dupes = [x for x in existing if x["id"] and x["id"] != "" and
                     x["normalized_text"].strip() and result["duplicate_similarity"](x["normalized_text"]) >= 0.82]
            status = "Possible duplicate" if dupes else "Submitted"
            audio_path = ""
            evidence_path = ""
            os.makedirs("uploads", exist_ok=True)
            if audio_bytes:
                audio_path = f"uploads/audio_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.wav"
                Path(audio_path).write_bytes(audio_bytes)
            if evidence:
                safe_name = Path(evidence.name).name.replace(" ", "_")
                evidence_path = f"uploads/{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{safe_name}"
                Path(evidence_path).write_bytes(evidence.getvalue())
            complaint_id = create_complaint({
                "name": citizen_name, "contact": contact, "language": language,
                "text": complaint_text, "normalized_text": result["normalized_text"],
                "department": result["department"], "subcategory": result["subcategory"],
                "risk": result["risk"], "risk_reason": result["risk_reason"],
                "key_phrases": ", ".join(result["key_phrases"]), "area": area,
                "lat": lat if lat else None, "lon": lon if lon else None,
                "status": status, "sla_hours": risk_sla_hours(result["risk"]),
                "audio_path": audio_path, "evidence_path": evidence_path
            })
            st.session_state["last_result"] = (complaint_id, result, status, language)
    if "last_result" in st.session_state:
        cid, result, status, lang = st.session_state["last_result"]
        st.success(f"Grievance registered · Tracking ID: {cid}")
        col1, col2, col3 = st.columns(3)
        col1.metric("Department", result["department"])
        col2.metric("Sub-category", result["subcategory"])
        col3.metric("Risk level", result["risk"])
        st.markdown(f"**Why this routing?** {result['explanation']}")
        st.markdown(f"**Risk reason:** {result['risk_reason']}")
        st.info(make_acknowledgement(cid, result, lang, status))
        if status == "Possible duplicate":
            st.warning("A similar grievance already exists. This submission is retained for review rather than silently discarded.")

elif page == "Officer Dashboard":
    st.markdown("## Officer command dashboard")
    st.caption("Public-facing views must never expose citizen names or contact details.")
    df = pd.DataFrame(get_complaints())
    if df.empty:
        st.info("No grievances yet. Submit a sample grievance from the Citizen Portal to populate the dashboard.")
    else:
        now = pd.Timestamp.now(tz=None)
        df["created_at"] = pd.to_datetime(df["created_at"])
        df["deadline"] = df["created_at"] + pd.to_timedelta(df["sla_hours"], unit="h")
        df["overdue"] = (df["deadline"] < now) & (~df["status"].isin(["Resolved","Closed"]))
        total = len(df)
        critical = int((df.risk == "Critical").sum())
        high = int((df.risk == "High").sum())
        overdue = int(df.overdue.sum())
        a,b,c,d = st.columns(4)
        a.metric("Total grievances", total)
        b.metric("Critical risk", critical, delta="Immediate review", delta_color="inverse")
        c.metric("High risk", high)
        d.metric("SLA overdue", overdue, delta="Requires action" if overdue else "Within deadlines", delta_color="inverse")
        st.markdown("### Risk overview")
        left, right = st.columns([1,1.3])
        with left:
            counts = df["risk"].value_counts().reindex(["Critical","High","Medium","Low"], fill_value=0).reset_index()
            counts.columns = ["Risk level","Complaints"]
            fig = px.pie(counts, names="Risk level", values="Complaints", hole=.62,
                         color="Risk level", color_discrete_map={"Critical":"#d92d45","High":"#f07838","Medium":"#e8b547","Low":"#239b83"})
            fig.update_layout(margin=dict(t=15,b=10,l=5,r=5), legend_title_text="")
            st.plotly_chart(fig, use_container_width=True)
        with right:
            dept = df.groupby("department").size().reset_index(name="Complaints").sort_values("Complaints", ascending=True)
            fig2 = px.bar(dept, x="Complaints", y="department", orientation="h", color="Complaints",
                          color_continuous_scale=["#b8d9f4","#236b9b"])
            fig2.update_layout(margin=dict(t=15,b=10,l=5,r=5), coloraxis_showscale=False, yaxis_title="")
            st.plotly_chart(fig2, use_container_width=True)
        st.markdown("### Complaint hotspots")
        geo = df.dropna(subset=["lat","lon"])
        geo = geo[(geo.lat != 0) & (geo.lon != 0)]
        if not geo.empty:
            figmap = px.scatter_mapbox(geo, lat="lat", lon="lon", color="risk", size_max=14,
                hover_name="area", hover_data={"risk":True,"department":True,"lat":False,"lon":False},
                zoom=9, height=390, color_discrete_map={"Critical":"#d92d45","High":"#f07838","Medium":"#e8b547","Low":"#239b83"})
            figmap.update_layout(mapbox_style="open-street-map", margin=dict(l=0,r=0,t=0,b=0))
            st.plotly_chart(figmap, use_container_width=True)
        else:
            st.caption("Add coordinates to complaints to display them on the hotspot map. The map uses OpenStreetMap tiles.")
        st.markdown("### Grievance queue")
        risks = st.multiselect("Filter by risk", ["Critical","High","Medium","Low"], default=["Critical","High","Medium","Low"])
        depts = st.multiselect("Filter by department", sorted(df.department.unique()), default=sorted(df.department.unique()))
        view = df[df.risk.isin(risks) & df.department.isin(depts)].copy()
        view["created_at"] = view["created_at"].dt.strftime("%Y-%m-%d %H:%M")
        public_cols = ["id","created_at","language","department","subcategory","risk","area","status","key_phrases","sla_hours","overdue"]
        st.dataframe(view[public_cols].sort_values(["risk","created_at"], ascending=[True,False]),
                     use_container_width=True, hide_index=True)
        st.markdown("### Update a grievance")
        ids = df["id"].tolist()
        selected = st.selectbox("Tracking ID", ids)
        new_status = st.selectbox("New status", ["Submitted","Assigned","In Progress","Resolved","Closed","Escalated"])
        if st.button("Save status update"):
            update_status(selected, new_status)
            st.success("Status updated.")
            st.rerun()
        st.download_button("Download anonymised CSV report", view[public_cols].to_csv(index=False),
                           file_name="civicai_anonymised_report.csv", mime="text/csv")
        st.markdown("### Weekly officer summary")
        week = df[df["created_at"] >= (pd.Timestamp.now() - pd.Timedelta(days=7))]
        summary = (f"CivicAI weekly report\nGenerated: {datetime.now():%Y-%m-%d %H:%M}\n"
                   f"Complaints in last 7 days: {len(week)}\n"
                   f"Critical: {(week.risk=='Critical').sum()}\nHigh: {(week.risk=='High').sum()}\n"
                   f"Medium: {(week.risk=='Medium').sum()}\nLow: {(week.risk=='Low').sum()}\n\n"
                   f"Department distribution:\n{week.department.value_counts().to_string()}")
        st.download_button("Download weekly summary (.txt)", summary, "weekly_civicai_report.txt")

elif page == "Live Local Context":
    st.markdown("## Live local context · Kurnool")
    st.write("Use authoritative public sources to add context to civic complaints. These sources provide context; they do not independently prove that a citizen's reported incident has occurred.")
    st.markdown("""
    <div class="panel">
      <h3>📍 Real-world location workflow</h3>
      <ol>
        <li>Citizen enters a street, landmark or area.</li>
        <li>OpenStreetMap geocoding returns a candidate location and coordinates.</li>
        <li>Citizen verifies the returned address before submitting.</li>
        <li>The complaint is stored with coordinates and plotted on the officer map.</li>
        <li>Officials verify the report before marking it confirmed or resolved.</li>
      </ol>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("### Trusted public information sources")
    st.markdown("""
    - **Kurnool CDMA / Municipal Administration:** [Kurnool municipal profile](https://kurnool.cdma.ap.gov.in/) and [Kurnool grievances dashboard](https://kurnool.cdma.ap.gov.in/ulbprofile/kurnool/grievances/)
    - **Andhra Pradesh CDMA grievance categories:** [Official grievance redressal page](https://cdma.ap.gov.in/services/grievances/)
    - **Andhra Pradesh State Disaster Management Authority:** [APSDMA GIS / Weather Watch portal](https://apsdmagis.ap.gov.in/weather-watch/portal-home.html)
    - **India Meteorological Department:** [Official API reference for forecasts, observations and district warnings](https://api.imd.gov.in/public/api_reference.html)
    - **Government open datasets:** [Open Government Data Platform India](https://data.gov.in/)
    - **Map and geocoding data:** [OpenStreetMap](https://www.openstreetmap.org/) · [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)
    """)
    st.markdown("### Data trust labels")
    st.markdown("""
    | Label | Meaning |
    |---|---|
    | Official source | Published by a government department or statutory agency |
    | Open map data | Community-maintained OpenStreetMap geographic data |
    | Citizen reported | Submitted by a citizen; not independently verified |
    | AI inferred | Model prediction; must be reviewed |
    | Field verified | Confirmed by an authorised official or documented inspection |
    """)
    st.warning("The public Kurnool grievance dashboard is a reference source, not an open API for importing individual case records. Do not scrape or expose private grievance records. Use an authorised integration or manually cited public aggregate data.")
    st.caption("Nominatim public service is rate-limited and intended for modest user-triggered lookups. This prototype performs one lookup only after a citizen clicks the button and caches the result for 24 hours. For larger deployments, use a permitted provider or host your own geocoder.")

elif page == "Model & Evaluation":
    st.markdown("## Model performance & evaluation")
    st.write("The prototype records model decisions and provides a small benchmark workflow. Replace simulated examples with a properly labelled, representative test set before making performance claims.")
    df = pd.DataFrame(get_complaints())
    if df.empty:
        st.info("Submit test complaints to see live system statistics.")
    else:
        st.metric("Evaluated complaint records", len(df))
        st.write("Observed routing distribution")
        st.bar_chart(df["department"].value_counts())
        st.write("Observed risk distribution")
        st.bar_chart(df["risk"].value_counts())
    st.markdown("### Required PS-17 success metrics")
    st.markdown("""
    - **Routing macro-F1:** calculate per-department precision/recall/F1 on a held-out labelled test set, then average department F1 scores.
    - **Duplicate-detection precision:** true duplicate pairs / all pairs flagged as duplicates.
    - **Average simulated resolution time:** mean time between submission and resolution in the simulation.
    """)
    st.warning("Do not report accuracy from the synthetic seed examples as real-world performance. Add a labelled test set and publish its source, licence, split method and results.")

elif page == "About & Limitations":
    st.markdown("## About this prototype")
    st.markdown("""
    CivicAI is a local, CPU-friendly prototype for PS-17: Citizen Grievance Classification & Smart Routing.

    **Included workflows**
    - Text complaint registration and voice-message capture.
    - Optional evidence attachment and location coordinates.
    - Regional-language selection and preservation of original text.
    - Department/sub-category classification, urgency scoring and routing explanation.
    - Similar-complaint screening, SLA tracking and anonymised dashboard.
    - Risk overview, location hotspot visualisation and weekly report export.

    **Important implementation limitations**
    - Voice recording is captured in the browser. Automatic transcription requires an optional local speech-recognition model; without it, provide the transcript in the form.
    - The starter classification and risk logic is a transparent baseline, not a validated production model.
    - Language options do not imply that every language has been validated for transcription, translation, acknowledgement and classification.
    - A complaint risk score is a triage aid, not a verified emergency diagnosis. Officials must review critical alerts.
    - The map requires user-provided coordinates and an internet connection for map tiles.
    - The app is a prototype, not a replacement for official emergency services.
    """)
    st.markdown("### Privacy")
    st.write("Citizen details are stored locally in SQLite for this prototype. Public dashboard tables omit names and contact details. For deployment, add authentication, role-based access, encryption, retention policies and secure file storage.")
