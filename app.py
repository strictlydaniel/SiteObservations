"""
Site Observations — stateless site visit report tool by Datum Engineers.
All data lives in session memory only. Export to Word doc and done.
"""

import streamlit as st
import uuid
import io
from datetime import datetime

st.set_page_config(
    page_title="Site Observations | Datum Engineers",
    page_icon="📐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Datum Engineers brand theme
# Primary:   #00BDCF  (gold accent)
# Dark bg:   #1A1A2E
# Card bg:   #16213E
# Text:      #FFFFFF
st.markdown("""
<style>
  /* Buttons */
  .stButton > button {
    min-height: 48px;
    font-size: 16px;
    width: 100%;
    border-radius: 4px;
    background-color: #00BDCF;
    color: #FFFFFF;
    font-weight: 700;
    border: none;
    letter-spacing: 0.03em;
  }
  .stButton > button:hover {
    background-color: #00a8b8;
    color: #FFFFFF;
  }
  /* Inputs */
  .stSelectbox > div, .stTextInput > div, .stTextArea > div { font-size: 16px; }
  /* Severity badges */
  .badge-high   { background:#7f1d1d; color:#fca5a5; padding:4px 12px; border-radius:4px; font-size:13px; font-weight:700; letter-spacing:0.05em; }
  .badge-medium { background:#78350f; color:#fcd34d; padding:4px 12px; border-radius:4px; font-size:13px; font-weight:700; letter-spacing:0.05em; }
  .badge-low    { background:#14532d; color:#86efac; padding:4px 12px; border-radius:4px; font-size:13px; font-weight:700; letter-spacing:0.05em; }
  .badge-info   { background:#1e3a5f; color:#93c5fd; padding:4px 12px; border-radius:4px; font-size:13px; font-weight:700; letter-spacing:0.05em; }
  /* Divider accent */
  hr { border-color: #00BDCF66; }
  /* Header branding */
  .datum-header {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    margin-bottom: 0.5rem;
  }
  .datum-title {
    font-size: 1.8rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: 0.04em;
    line-height: 1.1;
  }
  .datum-subtitle {
    font-size: 0.85rem;
    color: #00BDCF;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-top: 2px;
  }
</style>
""", unsafe_allow_html=True)

def datum_header(title, subtitle="Datum Engineers"):
    st.markdown(f"""
    <div class="datum-header">
      <div class="datum-title">{title}</div>
      <div class="datum-subtitle">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
CATEGORIES = [
    "Concrete", "Rebar / Reinforcement", "Steel", "Embed / Anchor",
    "Slab on Grade", "CMU / Masonry", "Connections", "Cladding / Coping",
    "Foundation", "Shoring / Shoring Removal", "Other",
]
DEFAULT_DRAWINGS = [
    ("S0.01", "General Notes"), ("S1.01", "Overall Site Plan"),
    ("S2.01", "Foundation Plan"), ("S2.02", "Foundation Details"),
    ("S3.01", "Framing Plan – Level 1"), ("S3.02", "Framing Plan – Level 2"),
    ("S3.03", "Framing Plan – Roof"), ("S4.01", "Sections"),
    ("S4.02", "Wall Sections"), ("S5.01", "Steel Details"),
    ("S5.02", "Concrete Details"), ("S5.03", "Connection Details"),
    ("S6.01", "Misc Details"),
]
GRID_LETTERS = [chr(c) for c in range(65, 91)]
GRID_NUMBERS = [str(n) for n in range(1, 21)]
SEV_EMOJI    = {"high": "🔴", "medium": "🟡", "low": "🟢", "info": "🔵"}
SEV_ORDER    = {"high": 0, "medium": 1, "low": 2, "info": 3}
SEV_LABEL    = {"high": "HIGH", "medium": "MEDIUM", "low": "LOW", "info": "INFO"}

# ── Session state defaults ────────────────────────────────────────────────────
def _init():
    defaults = {
        "page":         "setup",
        "project":      {},        # name, address, client, engineer, sheets[]
        "observations": [],        # list of obs dicts
        "edit_id":      None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init()

def go(page, **kwargs):
    st.session_state.page = page
    for k, v in kwargs.items():
        st.session_state[k] = v
    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: SETUP — project info (shown fresh each session)
# ═══════════════════════════════════════════════════════════════════════════════
def page_setup():
    datum_header("Site Observations", "Datum Engineers")
    st.caption("Fill in project info to get started. Nothing is saved — export your Word report when done.")

    new_proj = None
    with st.form("setup_form"):
        st.markdown("**Project information**")
        proj_no  = st.text_input("Project No.", placeholder="2024-001")
        name     = st.text_input("Project name *", placeholder="Frost Financial Center")
        address  = st.text_input("Address / location", placeholder="123 Main St, Round Rock TX")
        client   = st.text_input("Client")
        engineer = st.text_input("Reported by (Engineer)", placeholder="Jane Smith, PE")
        attending = st.text_input("Attending", placeholder="Contractor rep, Site super")

        st.markdown("**Drawing sheets** — one per line: `SHEET | Title`")
        raw_sheets = st.text_area(
            "Sheets",
            value="\n".join(f"{s} | {t}" for s, t in DEFAULT_DRAWINGS),
            height=180,
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Start inspection ➜", use_container_width=True, type="primary")
        if submitted and name.strip():
            sheets = []
            for line in raw_sheets.strip().splitlines():
                parts = [p.strip() for p in line.split("|")]
                if len(parts) == 2 and parts[0]:
                    sheets.append({"number": parts[0], "title": parts[1]})
            new_proj = {
                "proj_no":   proj_no.strip(),
                "name":      name.strip(),
                "address":   address.strip(),
                "client":    client.strip(),
                "engineer":  engineer.strip(),
                "attending": attending.strip(),
                "sheets":    sheets,
            }
        elif submitted:
            st.error("Project name is required.")

    if new_proj:
        st.session_state.project      = new_proj
        st.session_state.observations = []
        go("project")

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: PROJECT — observation list
# ═══════════════════════════════════════════════════════════════════════════════
def page_project():
    proj = st.session_state.project
    obs  = st.session_state.observations

    col_back, col_title = st.columns([1, 5])
    with col_back:
        if st.button("← Back"):
            go("setup")
    with col_title:
        datum_header(proj['name'], proj.get("address") or "Datum Engineers")

    high   = sum(1 for o in obs if o["severity"] == "high")
    medium = sum(1 for o in obs if o["severity"] == "medium")
    low    = sum(1 for o in obs if o["severity"] == "low")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total",     len(obs))
    c2.metric("🔴 High",   high)
    c3.metric("🟡 Medium", medium)
    c4.metric("🟢 Low",    low)

    st.divider()

    if st.button("➕  Add observation", use_container_width=True, type="primary"):
        go("capture", edit_id=None)

    if obs:
        if st.button("📄  Export Word report", use_container_width=True):
            go("report")

    st.divider()

    if not obs:
        st.info("No observations yet — tap **Add observation** to start.")
        return

    filter_sev = st.selectbox("Filter by severity", ["All", "High", "Medium", "Low", "Info"],
                               label_visibility="collapsed")
    filtered = obs if filter_sev == "All" else [
        o for o in obs if o["severity"].lower() == filter_sev.lower()
    ]
    st.caption(f"Showing {len(filtered)} of {len(obs)} observations")

    for o in reversed(filtered):
        emoji = SEV_EMOJI.get(o["severity"], "🔵")
        loc   = f"{o.get('sheet_ref','—')}  {o.get('grid_ref','')}".strip()
        with st.expander(f"{emoji}  {o.get('category','')}  |  {loc}  —  {o.get('note','')[:50]}…"):
            if o.get("photos"):
                cols = st.columns(min(len(o["photos"]), 3))
                for i, ph in enumerate(o["photos"]):
                    cols[i % 3].image(ph["bytes"], caption=ph["name"], use_container_width=True)
            st.markdown(f"**Note:** {o.get('note','')}")
            st.markdown(f"**Sheet:** {o.get('sheet_ref','—')}  |  **Grid:** {o.get('grid_ref','—')}  |  **Severity:** {o['severity'].upper()}")
            st.caption(f"Logged: {o.get('timestamp','')[:19].replace('T',' ')}")

            col_edit, col_del = st.columns(2)
            with col_edit:
                if st.button("✏️ Edit", key=f"edit_{o['id']}"):
                    go("capture", edit_id=o["id"])
            with col_del:
                if st.button("🗑️ Delete", key=f"del_{o['id']}"):
                    st.session_state.observations = [x for x in obs if x["id"] != o["id"]]
                    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: CAPTURE — add / edit observation
# ═══════════════════════════════════════════════════════════════════════════════
def page_capture():
    proj    = st.session_state.project
    obs_all = st.session_state.observations
    edit_id = st.session_state.get("edit_id")
    existing = next((o for o in obs_all if o["id"] == edit_id), None) if edit_id else None

    col_back, col_title = st.columns([1, 5])
    with col_back:
        if st.button("← Back"):
            go("project", edit_id=None)
    with col_title:
        datum_header("Edit Observation" if existing else "New Observation", "Datum Engineers")

    sheet_options = [f"{s['number']} — {s['title']}" for s in proj.get("sheets", [])]
    sheet_numbers = [s["number"] for s in proj.get("sheets", [])]

    def_sheet_idx  = 0
    def_grid_l     = "C"
    def_grid_n     = "3"
    def_category   = CATEGORIES[0]
    def_severity   = "medium"
    def_note       = ""

    if existing:
        sr = existing.get("sheet_ref", "")
        def_sheet_idx = sheet_numbers.index(sr) if sr in sheet_numbers else 0
        gr = existing.get("grid_ref", "C3")
        def_grid_l  = gr[0]  if gr and gr[0] in GRID_LETTERS else "C"
        def_grid_n  = gr[1:] if gr and gr[1:] in GRID_NUMBERS else "3"
        def_category = existing.get("category", CATEGORIES[0])
        def_severity = existing.get("severity", "medium")
        def_note     = existing.get("note", "")

    new_obs = None
    with st.form("capture_form", clear_on_submit=False):
        st.markdown("**Photos**")
        photos = st.file_uploader(
            "Take photo or upload",
            type=["jpg", "jpeg", "png", "heic"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )
        if existing and existing.get("photos"):
            st.caption(f"{len(existing['photos'])} existing photo(s) — uploading new ones replaces them")

        st.markdown("**Drawing reference**")
        sheet_sel = st.selectbox("Sheet", sheet_options, index=def_sheet_idx,
                                  label_visibility="collapsed")
        col_gl, col_gn = st.columns(2)
        with col_gl:
            grid_letter = st.selectbox("Grid letter", GRID_LETTERS,
                                        index=GRID_LETTERS.index(def_grid_l),
                                        label_visibility="collapsed")
        with col_gn:
            grid_number = st.selectbox("Grid number", GRID_NUMBERS,
                                        index=GRID_NUMBERS.index(def_grid_n),
                                        label_visibility="collapsed")

        st.markdown("**Category**")
        category = st.selectbox("Category", CATEGORIES,
                                  index=CATEGORIES.index(def_category) if def_category in CATEGORIES else 0,
                                  label_visibility="collapsed")

        st.markdown("**Severity**")
        severity = st.select_slider("Severity", options=["info", "low", "medium", "high"],
                                     value=def_severity, label_visibility="collapsed")

        st.markdown("**Field note**")
        note = st.text_area("Note", value=def_note, height=120,
                             placeholder="e.g. Exposed rebar at NE corner of footing, approx 6 in. cover missing",
                             label_visibility="collapsed")

        submitted = st.form_submit_button(
            "💾  Save" if not existing else "💾  Update",
            use_container_width=True, type="primary",
        )
        if submitted and not note.strip():
            st.error("Please add a field note before saving.")
        elif submitted:
            sheet_ref = sheet_sel.split(" — ")[0] if sheet_sel else ""
            grid_ref  = f"{grid_letter}{grid_number}"

            # Store photo bytes in memory (no disk)
            if photos:
                photo_list = [{"name": p.name, "bytes": p.read()} for p in photos]
            else:
                photo_list = existing.get("photos", []) if existing else []

            new_obs = {
                "id":        existing["id"] if existing else str(uuid.uuid4())[:8],
                "timestamp": existing.get("timestamp", datetime.now().isoformat()) if existing else datetime.now().isoformat(),
                "photos":    photo_list,
                "note":      note.strip(),
                "sheet_ref": sheet_ref,
                "grid_ref":  grid_ref,
                "severity":  severity,
                "category":  category,
            }

    if new_obs:
        if existing:
            st.session_state.observations = [new_obs if o["id"] == new_obs["id"] else o for o in obs_all]
        else:
            st.session_state.observations.append(new_obs)
        go("project", edit_id=None)

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: REPORT — build and download Word doc
# ═══════════════════════════════════════════════════════════════════════════════
def page_report():
    proj = st.session_state.project
    obs  = st.session_state.observations

    col_back, col_title = st.columns([1, 5])
    with col_back:
        if st.button("← Back"):
            go("project")
    with col_title:
        datum_header("Export Report", proj["name"])

    if not obs:
        st.warning("No observations to export.")
        return

    export = None
    with st.form("report_form"):
        st.markdown("**Report settings**")
        visit_date    = st.date_input("Site visit date", value=datetime.today())
        time_in_out   = st.text_input("Time (In / Out)", placeholder="8:00 AM / 11:30 AM")
        areas_observed = st.text_input("Areas observed", placeholder="Level 3 deck, Grid C-F / 1-5")
        progress      = st.text_area("Progress of work", height=80,
                                      placeholder="Concrete pour in progress on Level 3...")
        purpose       = st.text_area("Purpose of visit", height=80,
                                      placeholder="Observe formwork and reinforcing prior to concrete pour...")
        min_severity  = st.select_slider(
            "Include observations with severity ≥",
            options=["info", "low", "medium", "high"], value="low",
        )
        export = st.form_submit_button("📄  Build Word report", use_container_width=True, type="primary")

    if not export:
        return

    filtered = [o for o in obs if SEV_ORDER.get(o.get("severity", "info"), 0) >= SEV_ORDER[min_severity]]
    if not filtered:
        st.warning("No observations match the selected severity filter.")
        return

    with st.spinner("Building report…"):
        docx_bytes = _build_docx(
            proj, filtered,
            visit_date=str(visit_date),
            time_in_out=time_in_out,
            areas_observed=areas_observed,
            progress=progress,
            purpose=purpose,
        )

    ts        = datetime.now().strftime("%Y%m%d_%H%M")
    safe_name = proj["name"].replace(" ", "_")

    st.success(f"Report ready — {len(filtered)} observation(s).")
    st.download_button(
        "⬇️  Download Word report (.docx)",
        data=docx_bytes,
        file_name=f"FieldReport_{safe_name}_{ts}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True,
    )

# ── Word doc builder — uses POR.docx as template ─────────────────────────────
def _build_docx(proj, observations, visit_date, time_in_out="",
                areas_observed="", progress="", purpose="") -> bytes:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    import copy, os

    # Load template to inherit header (Datum logo), footer, page size, styles
    template_path = os.path.join(os.path.dirname(__file__), "POR.docx")
    doc = Document(template_path)

    # Clear all body content except the final sectPr (preserves header/footer refs)
    body = doc.element.body
    sect_pr = body.find(qn("w:sectPr"))
    for child in list(body):
        if child is not sect_pr:
            body.remove(child)

    # Helper: add a run with bold label + normal value in one paragraph
    def kv_para(label, value, bold_label=True):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        r1 = p.add_run(f"{label}:  ")
        r1.bold = bold_label
        r1.font.size = Pt(9)
        r2 = p.add_run(value or "")
        r2.font.size = Pt(9)
        return p

    # Helper: add a page break paragraph
    def page_break():
        p = doc.add_paragraph()
        run = p.add_run()
        run.add_break(__import__("docx.enum.text", fromlist=["WD_BREAK_TYPE"])
                      if False else None)
        from docx.oxml import OxmlElement as OE
        br = OE("w:br")
        br.set(qn("w:type"), "page")
        run._r.append(br)

    obs_sorted = sorted(observations, key=lambda o: (
        SEV_ORDER.get(o.get("severity", "info"), 4), o.get("sheet_ref", "")))

    for idx, o in enumerate(obs_sorted):
        sev     = o.get("severity", "info")
        obs_num = f"{idx + 1}"
        sev_txt = SEV_LABEL.get(sev, sev.upper())

        # ── Cover table (matches POR.docx layout) ──────────────────────────
        tbl = doc.add_table(rows=6, cols=2)
        tbl.style = "Table Grid"
        tbl.autofit = False

        # Set column widths  (total = 9360 DXA for 8.5" with 0.75" margins)
        for row in tbl.rows:
            row.cells[0].width = Inches(1.8)
            row.cells[1].width = Inches(5.5)

        def tbl_kv(row_idx, label, value):
            c0, c1 = tbl.rows[row_idx].cells
            c0.paragraphs[0].clear()
            r = c0.paragraphs[0].add_run(label)
            r.bold = True
            r.font.size = Pt(9)
            c1.paragraphs[0].clear()
            r2 = c1.paragraphs[0].add_run(value or "")
            r2.font.size = Pt(9)

        tbl_kv(0, "PROJECT NO.",   proj.get("proj_no", ""))
        tbl_kv(1, "PROJECT NAME:", proj.get("name", ""))
        tbl_kv(2, "CLIENT:",       proj.get("client", ""))
        tbl_kv(3, "REPORTED BY:",  proj.get("engineer", ""))
        tbl_kv(4, "DATE:",         visit_date)
        tbl_kv(5, "AREAS OBSERVED:", areas_observed)

        doc.add_paragraph()

        # ── Progress / Purpose (first obs only) ────────────────────────────
        if idx == 0 and (progress or purpose):
            if progress:
                h = doc.add_paragraph()
                h.add_run("PROGRESS OF WORK:").bold = True
                doc.add_paragraph(progress)
            if purpose:
                h2 = doc.add_paragraph()
                h2.add_run("PURPOSE OF VISIT:").bold = True
                doc.add_paragraph(purpose)
            doc.add_paragraph()

        # ── Observation heading ─────────────────────────────────────────────
        head = doc.add_paragraph()
        head.paragraph_format.space_after = Pt(4)
        r = head.add_run(f"ITEM {obs_num}  —  {o.get('category', '').upper()}")
        r.bold = True
        r.font.size = Pt(11)
        SEV_COLOR = {
            "high":   RGBColor(0x99, 0x1b, 0x1b),
            "medium": RGBColor(0x85, 0x4d, 0x0e),
            "low":    RGBColor(0x16, 0x65, 0x34),
            "info":   RGBColor(0x1e, 0x40, 0xaf),
        }
        r.font.color.rgb = SEV_COLOR.get(sev, RGBColor(0, 0, 0))

        kv_para("Sheet / Grid", f"{o.get('sheet_ref', '—')} / {o.get('grid_ref', '—')}")
        kv_para("Severity",     sev_txt)
        kv_para("Attending",    proj.get("attending", ""))

        doc.add_paragraph()

        # ── Observation table (ITEM # | OBSERVATION | ACTION ITEM) ─────────
        obs_tbl = doc.add_table(rows=2, cols=3)
        obs_tbl.style = "Table Grid"
        obs_tbl.autofit = False

        # Header row
        hdr = obs_tbl.rows[0]
        for cell, txt in zip(hdr.cells, ["ITEM #", "OBSERVATION", "ACTION ITEM"]):
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(txt)
            run.bold = True
            run.font.size = Pt(9)
            cell.width = Inches(0.7 if txt == "ITEM #" else 4.0 if txt == "OBSERVATION" else 2.9)

        # Data row
        data = obs_tbl.rows[1]
        data.cells[0].paragraphs[0].add_run(obs_num).font.size = Pt(9)
        data.cells[1].paragraphs[0].add_run(o.get("note", "")).font.size = Pt(9)
        data.cells[2].paragraphs[0].add_run("").font.size = Pt(9)  # blank action item for engineer to fill

        doc.add_paragraph()

        # ── Photos ─────────────────────────────────────────────────────────
        for ph in o.get("photos", []):
            try:
                img_stream = io.BytesIO(ph["bytes"])
                doc.add_picture(img_stream, width=Inches(6.0))
                cap = doc.add_paragraph(
                    f"Photo — Item {obs_num}  |  Sheet {o.get('sheet_ref', '')} / Grid {o.get('grid_ref', '')}"
                )
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in cap.runs:
                    run.italic = True
                    run.font.size = Pt(8)
                doc.add_paragraph()
            except Exception:
                pass

        # Page break between observations (not after last)
        if idx < len(obs_sorted) - 1:
            page_break()

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

# ── Router ────────────────────────────────────────────────────────────────────
page = st.session_state.page
if   page == "setup":   page_setup()
elif page == "project": page_project()
elif page == "capture": page_capture()
elif page == "report":  page_report()
else:                   go("setup")
