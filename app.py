"""
app.py  —  Hospital Bed Allocation System
Streamlit GUI  ×  C Backend (Min-Heap + Linked List)
"""

import streamlit as st
import pandas as pd
import os, sys, subprocess
import plotly.graph_objects as go
import plotly.express as px

# ── Make sure bridge can find the binary ───────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
import hospital_bridge as hb

# ══════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ══════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="MediAlloc — Hospital Bed System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════
#  CUSTOM CSS
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Mono&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* ── sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stNumberInput label,
[data-testid="stSidebar"] .stTextInput label { color: #94a3b8 !important; font-size: 0.75rem; font-weight:600; letter-spacing:.05em; text-transform:uppercase; }

/* ── metric cards ── */
[data-testid="metric-container"] {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px;
}

/* ── header ── */
.hosp-header {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 60%, #0369a1 100%);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    color: white;
}
.hosp-header h1 { margin:0; font-size:2rem; font-weight:700; letter-spacing:-.02em; }
.hosp-header p  { margin:.4rem 0 0; color:#93c5fd; font-size:.95rem; }

/* ── alert boxes ── */
.alert-ok    { background:#dcfce7; border-left:4px solid #16a34a; border-radius:8px; padding:12px 16px; color:#14532d; margin:8px 0; }
.alert-err   { background:#fee2e2; border-left:4px solid #dc2626; border-radius:8px; padding:12px 16px; color:#7f1d1d; margin:8px 0; }

/* ── priority badges ── */
.badge-emergency { background:#fee2e2; color:#991b1b; padding:3px 10px; border-radius:20px; font-size:.75rem; font-weight:600; }
.badge-icu       { background:#fef3c7; color:#92400e; padding:3px 10px; border-radius:20px; font-size:.75rem; font-weight:600; }
.badge-general   { background:#dbeafe; color:#1e40af; padding:3px 10px; border-radius:20px; font-size:.75rem; font-weight:600; }
.badge-occupied  { background:#fde8d8; color:#c2410c; padding:3px 10px; border-radius:20px; font-size:.75rem; font-weight:600; }
.badge-free      { background:#d1fae5; color:#065f46; padding:3px 10px; border-radius:20px; font-size:.75rem; font-weight:600; }

/* ── section headers ── */
.section-title {
    font-size:1.1rem; font-weight:700; color:#0f172a;
    border-bottom:2px solid #3b82f6; padding-bottom:6px; margin:1.2rem 0 .8rem;
}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════
WARD_COLORS = {"Emergency": "#ef4444", "ICU": "#f59e0b", "General": "#3b82f6"}
PRIORITY_MAP = {1: "Emergency", 2: "ICU", 3: "General"}
WARD_OPTIONS  = ["Emergency", "ICU", "General"]
PRIORITY_OPTIONS = {
    "🔴 Emergency (Priority 1)": 1,
    "🟡 ICU (Priority 2)":       2,
    "🔵 General (Priority 3)":   3,
}

def show_result(res: dict):
    if res.get("status") == "ok":
        st.markdown(f'<div class="alert-ok">✅ {res["message"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="alert-err">❌ {res["message"]}</div>', unsafe_allow_html=True)

def priority_badge(p_name: str) -> str:
    cls = f"badge-{p_name.lower()}"
    icons = {"Emergency":"🔴","ICU":"🟡","General":"🔵"}
    return f'<span class="{cls}">{icons.get(p_name,"")} {p_name}</span>'

def status_badge(s: str) -> str:
    cls = "badge-occupied" if s == "Occupied" else "badge-free"
    icon = "🛏️" if s == "Occupied" else "✅"
    return f'<span class="{cls}">{icon} {s}</span>'

# ══════════════════════════════════════════════════════════════════
#  HEADER
# ══════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hosp-header">
  <h1>🏥 MediAlloc — Hospital Bed Allocation System</h1>
  <p>Smart allocation using <b>Min-Heap Priority Queue</b> + <b>Linked List Bed Management</b> (C Backend)</p>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
#  LIVE STATS ROW
# ══════════════════════════════════════════════════════════════════
stats = hb.get_stats()
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("🏨 Total Beds",    stats.get("total_beds", 0))
with col2:
    st.metric("🛏️ Occupied",      stats.get("occupied", 0),
              delta=f"-{stats.get('free',0)} free", delta_color="inverse")
with col3:
    st.metric("✅ Available",     stats.get("free", 0))
with col4:
    st.metric("⏳ Waiting",       stats.get("waiting", 0))
with col5:
    occ = stats.get("occupied", 0)
    total = stats.get("total_beds", 1)
    pct = round(occ / total * 100) if total else 0
    st.metric("📊 Occupancy %",   f"{pct}%")

st.divider()

# ══════════════════════════════════════════════════════════════════
#  SIDEBAR — ACTIONS
# ══════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ Actions")
    action = st.radio("Select Action", [
        "➕ Add Patient to Queue",
        "🛏️ Add New Bed",
        "⚡ Auto-Allocate (Smart)",
        "🔗 Manual Bed Allocation",
        "🚪 Discharge Patient",
        "🗑️ Reset All Data",
        "🌱 Load Sample Data",
    ], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("### 📖 Data Structures")
    st.markdown("""
**Min-Heap** *(Priority Queue)*
- Stores waiting patients
- Always serves Emergency → ICU → General
- O(log n) insert & extract

**Linked List** *(Bed Manager)*
- Each node = one bed
- O(1) add/remove bed
- Linear search for free bed by ward
    """)

# ══════════════════════════════════════════════════════════════════
#  MAIN AREA — split into two columns
# ══════════════════════════════════════════════════════════════════
left, right = st.columns([3, 2], gap="large")

# ── LEFT: Action Panel ─────────────────────────────────────────
with left:

    # ── ADD PATIENT ────────────────────────────────────────────
    if action == "➕ Add Patient to Queue":
        st.markdown('<div class="section-title">➕ Add Patient to Waiting Queue</div>', unsafe_allow_html=True)
        st.caption("Patients are inserted into the **Min-Heap** sorted by priority + arrival time.")

        c1, c2 = st.columns(2)
        pid    = c1.number_input("Patient ID",   min_value=1, max_value=9999, value=101, step=1)
        name   = c2.text_input("Patient Name",   placeholder="e.g. Rahul Sharma")
        prio_label = st.selectbox("Priority", list(PRIORITY_OPTIONS.keys()))
        ward   = st.selectbox("Ward", WARD_OPTIONS)

        if st.button("Add to Queue", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Please enter patient name.")
            else:
                res = hb.add_patient(pid, name, PRIORITY_OPTIONS[prio_label], ward)
                show_result(res)
                st.rerun()

    # ── ADD BED ────────────────────────────────────────────────
    elif action == "🛏️ Add New Bed":
        st.markdown('<div class="section-title">🛏️ Add New Bed (Linked List Node)</div>', unsafe_allow_html=True)
        st.caption("Each bed is a **node** in the singly linked list.")

        c1, c2 = st.columns(2)
        bed_id = c1.number_input("Bed ID", min_value=1, max_value=999, value=1, step=1)
        ward   = c2.selectbox("Ward", WARD_OPTIONS)

        if st.button("Add Bed", type="primary", use_container_width=True):
            res = hb.add_bed(bed_id, ward)
            show_result(res)
            st.rerun()

    # ── AUTO ALLOCATE ──────────────────────────────────────────
    elif action == "⚡ Auto-Allocate (Smart)":
        st.markdown('<div class="section-title">⚡ Smart Auto-Allocation</div>', unsafe_allow_html=True)
        st.info("""
**How it works:**
1. **Heap pop** → extracts highest-priority waiting patient (Emergency first)
2. **Linked List scan** → finds first free bed in matching ward
3. Assigns patient → bed, updates both structures
        """)

        if st.button("🚀 Auto-Allocate Now", type="primary", use_container_width=True):
            res = hb.auto_allocate()
            show_result(res)
            st.rerun()

    # ── MANUAL ALLOCATE ────────────────────────────────────────
    elif action == "🔗 Manual Bed Allocation":
        st.markdown('<div class="section-title">🔗 Manual Bed Allocation</div>', unsafe_allow_html=True)

        beds     = hb.get_bed_status()
        queue    = hb.get_queue_status()
        free_beds = [b for b in beds if b["status"] == "Free"]

        c1, c2 = st.columns(2)
        if free_beds:
            bed_choice = c1.selectbox("Select Free Bed",
                [f"Bed {b['bed_id']} — {b['ward']}" for b in free_beds])
            chosen_bed_id = int(bed_choice.split()[1])
        else:
            c1.warning("No free beds available.")
            chosen_bed_id = None

        if queue:
            pat_choice = c2.selectbox("Select Waiting Patient",
                [f"[P{p['priority']}] {p['name']} (ID:{p['patient_id']}) — {p['ward']}" for p in queue])
            chosen_pat_id = int(pat_choice.split("ID:")[1].split(")")[0])
        else:
            c2.warning("No patients in queue.")
            chosen_pat_id = None

        if st.button("Allocate", type="primary", use_container_width=True,
                     disabled=(chosen_bed_id is None or chosen_pat_id is None)):
            res = hb.allocate_bed(chosen_bed_id, chosen_pat_id)
            show_result(res)
            st.rerun()

    # ── DISCHARGE ──────────────────────────────────────────────
    elif action == "🚪 Discharge Patient":
        st.markdown('<div class="section-title">🚪 Discharge Patient</div>', unsafe_allow_html=True)

        beds = hb.get_bed_status()
        occ  = [b for b in beds if b["status"] == "Occupied"]

        if occ:
            choice = st.selectbox("Select Occupied Bed",
                [f"Bed {b['bed_id']} ({b['ward']}) — {b['patient_name']}" for b in occ])
            dis_bed_id = int(choice.split()[1])

            if st.button("Discharge", type="primary", use_container_width=True):
                res = hb.discharge(dis_bed_id)
                show_result(res)
                st.rerun()
        else:
            st.info("No occupied beds to discharge from.")

    # ── RESET ──────────────────────────────────────────────────
    elif action == "🗑️ Reset All Data":
        st.markdown('<div class="section-title">⚠️ Reset All Data</div>', unsafe_allow_html=True)
        st.warning("This will delete ALL beds and patients permanently.")
        if st.button("🗑️ Confirm Reset", type="primary", use_container_width=True):
            res = hb.reset_all()
            show_result(res)
            st.rerun()

    # ── SAMPLE DATA ────────────────────────────────────────────
    elif action == "🌱 Load Sample Data":
        st.markdown('<div class="section-title">🌱 Load Sample Data</div>', unsafe_allow_html=True)
        st.info("Adds 12 beds and 8 sample patients for demonstration.")

        if st.button("Load Sample Data", type="primary", use_container_width=True):
            msgs = []
            # Beds
            for bid, ward in [(1,"Emergency"),(2,"Emergency"),(3,"Emergency"),
                               (4,"ICU"),(5,"ICU"),(6,"ICU"),
                               (7,"General"),(8,"General"),(9,"General"),
                               (10,"General"),(11,"General"),(12,"General")]:
                r = hb.add_bed(bid, ward)
                msgs.append(r["message"])

            # Patients
            patients = [
                (1001,"Arjun Mehta",    1,"Emergency"),
                (1002,"Priya Sharma",   2,"ICU"),
                (1003,"Rahul Verma",    3,"General"),
                (1004,"Sunita Patil",   1,"Emergency"),
                (1005,"Vikram Singh",   2,"ICU"),
                (1006,"Anita Joshi",    3,"General"),
                (1007,"Deepak Kumar",   1,"Emergency"),
                (1008,"Meera Reddy",    2,"ICU"),
            ]
            for pid, name, prio, ward in patients:
                r = hb.add_patient(pid, name, prio, ward)
                msgs.append(r["message"])

            st.success(f"✅ Loaded {len(msgs)} records successfully!")
            st.rerun()

# ── RIGHT: Charts ──────────────────────────────────────────────
with right:

    # ── Occupancy donut ──────────────────────────────────────
    st.markdown('<div class="section-title">📊 Bed Occupancy</div>', unsafe_allow_html=True)
    if stats.get("total_beds", 0):
        fig_donut = go.Figure(go.Pie(
            labels=["Occupied", "Available"],
            values=[stats.get("occupied",0), stats.get("free",0)],
            hole=0.6,
            marker_colors=["#ef4444","#22c55e"],
            textinfo="label+percent",
        ))
        fig_donut.update_layout(
            showlegend=False,
            margin=dict(t=10, b=10, l=10, r=10),
            height=220,
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("Add beds to see chart.")

    # ── Ward breakdown bar ───────────────────────────────────
    st.markdown('<div class="section-title">🏥 Ward Breakdown</div>', unsafe_allow_html=True)
    beds = hb.get_bed_status()
    if beds:
        ward_data = {}
        for b in beds:
            w = b["ward"]
            if w not in ward_data:
                ward_data[w] = {"Occupied": 0, "Free": 0}
            ward_data[w][b["status"]] += 1

        df_ward = pd.DataFrame([
            {"Ward": w, "Status": s, "Count": c}
            for w, d in ward_data.items()
            for s, c in d.items()
        ])
        fig_bar = px.bar(df_ward, x="Ward", y="Count", color="Status",
                         color_discrete_map={"Occupied":"#ef4444","Free":"#22c55e"},
                         barmode="stack", height=200)
        fig_bar.update_layout(
            margin=dict(t=10,b=10,l=10,r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=1.15),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Priority queue info ──────────────────────────────────
    queue = hb.get_queue_status()
    st.markdown('<div class="section-title">⏳ Queue Snapshot</div>', unsafe_allow_html=True)
    if queue:
        p_counts = {"Emergency":0,"ICU":0,"General":0}
        for p in queue:
            p_counts[p["priority_name"]] += 1
        for pname, cnt in p_counts.items():
            if cnt:
                color = {"Emergency":"#ef4444","ICU":"#f59e0b","General":"#3b82f6"}[pname]
                st.markdown(f"""
                <div style="display:flex;justify-content:space-between;align-items:center;
                     padding:8px 12px;border-radius:8px;background:#f8fafc;margin:4px 0;
                     border-left:4px solid {color}">
                  <span style="font-weight:600">{pname}</span>
                  <span style="font-size:1.2rem;font-weight:700;color:{color}">{cnt}</span>
                </div>""", unsafe_allow_html=True)
    else:
        st.success("✅ No patients waiting!")

# ══════════════════════════════════════════════════════════════════
#  BOTTOM TABLES
# ══════════════════════════════════════════════════════════════════
st.divider()
tab1, tab2, tab3 = st.tabs(["🛏️ All Beds", "⏳ Waiting Queue", "ℹ️ About Data Structures"])

# ── Tab 1: Bed Table ─────────────────────────────────────────
with tab1:
    beds = hb.get_bed_status()
    if beds:
        # Sort: Emergency first, then ICU, then General
        ward_order = {"Emergency": 0, "ICU": 1, "General": 2}
        beds_sorted = sorted(beds, key=lambda x: (ward_order.get(x["ward"],3), x["bed_id"]))

        # Build HTML table
        rows = ""
        for b in beds_sorted:
            s_badge = status_badge(b["status"])
            w_color = WARD_COLORS.get(b["ward"], "#64748b")
            hrs_str = f"{b['hours']}h" if b["hours"] else "—"
            rows += f"""
            <tr>
              <td style="font-family:monospace;font-weight:700">#{b['bed_id']}</td>
              <td><span style="background:{w_color}22;color:{w_color};padding:3px 10px;border-radius:20px;font-size:.8rem;font-weight:600">{b['ward']}</span></td>
              <td>{s_badge}</td>
              <td>{b['patient_name'] if b['patient_name'] != 'None' else '—'}</td>
              <td style="font-family:monospace">{b['patient_id'] if b['patient_id'] else '—'}</td>
              <td>{hrs_str}</td>
            </tr>"""

        st.markdown(f"""
        <table style="width:100%;border-collapse:collapse;font-size:.88rem">
          <thead>
            <tr style="background:#f1f5f9">
              <th style="padding:10px;text-align:left">Bed ID</th>
              <th style="padding:10px;text-align:left">Ward</th>
              <th style="padding:10px;text-align:left">Status</th>
              <th style="padding:10px;text-align:left">Patient</th>
              <th style="padding:10px;text-align:left">PID</th>
              <th style="padding:10px;text-align:left">Stay</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
        """, unsafe_allow_html=True)
    else:
        st.info("No beds added yet. Use 'Add New Bed' or 'Load Sample Data'.")

# ── Tab 2: Queue Table ───────────────────────────────────────
with tab2:
    queue = hb.get_queue_status()
    if queue:
        rows = ""
        for i, p in enumerate(queue):
            p_badge = priority_badge(p["priority_name"])
            w_color = WARD_COLORS.get(p["ward"], "#64748b")
            wait = p["wait_minutes"]
            wait_str = f"{wait}m" if wait < 60 else f"{wait//60}h {wait%60}m"
            rank_color = "#ef4444" if i==0 else ("#f59e0b" if i==1 else "#3b82f6")
            rows += f"""
            <tr style="{'background:#fff7ed' if i==0 else ''}">
              <td style="font-weight:700;color:{rank_color}">#{i+1}</td>
              <td>{p['name']}</td>
              <td style="font-family:monospace">{p['patient_id']}</td>
              <td>{p_badge}</td>
              <td><span style="background:{w_color}22;color:{w_color};padding:3px 10px;border-radius:20px;font-size:.8rem;font-weight:600">{p['ward']}</span></td>
              <td style="font-family:monospace;color:{'#dc2626' if wait>30 else '#16a34a'}">{wait_str}</td>
            </tr>"""

        st.markdown(f"""
        <table style="width:100%;border-collapse:collapse;font-size:.88rem">
          <thead>
            <tr style="background:#f1f5f9">
              <th style="padding:10px;text-align:left">Rank</th>
              <th style="padding:10px;text-align:left">Patient</th>
              <th style="padding:10px;text-align:left">ID</th>
              <th style="padding:10px;text-align:left">Priority</th>
              <th style="padding:10px;text-align:left">Ward</th>
              <th style="padding:10px;text-align:left">Wait</th>
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
        """, unsafe_allow_html=True)
        st.caption("🏆 Rank #1 is next to be allocated. Min-Heap ensures Emergency always goes first.")
    else:
        st.success("✅ No patients currently waiting!")

# ── Tab 3: DS explanation ───────────────────────────────────
with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
### 🔺 Min-Heap (Priority Queue)
**Used for:** Patient Waiting Queue

A **complete binary tree** where parent ≤ children.
The root always holds the highest-priority patient.

```
          Patient(P1, Emergency)
         /                      \\
Patient(P2, ICU)        Patient(P1, Emergency)
    /
Patient(P3, General)
```

| Operation | Time Complexity |
|-----------|----------------|
| Insert    | O(log n)        |
| Extract Min | O(log n)      |
| Peek Min  | O(1)           |
| Search    | O(n)           |

**Priority:** Emergency(1) < ICU(2) < General(3)
Ties broken by **arrival time** (FIFO within same priority).
        """)

    with col_b:
        st.markdown("""
### 🔗 Singly Linked List
**Used for:** Bed Management

Each bed is a **node** with a pointer to the next bed.
```
HEAD → [Bed1|Emg|Free] → [Bed2|ICU|Occ] → [Bed3|Gen|Free] → NULL
```

| Operation        | Complexity |
|------------------|-----------|
| Add bed          | O(1)       |
| Find bed by ID   | O(n)       |
| Find free bed    | O(n)       |
| Remove/discharge | O(1)       |

**Advantages:** Dynamic size, efficient insertions,
no memory pre-allocation needed.

---
### ⚡ Auto-Allocation Algorithm
1. Heap-pop → get top-priority patient
2. Traverse linked list → find first free bed in matching ward
3. Link patient → bed, update both structures
4. Persist to file

**Worst case:** O(log n + m) where m = beds in ward
        """)

# ── Footer ──────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style="text-align:center;color:#94a3b8;font-size:.8rem;padding:8px">
  🏥 MediAlloc | Data Structures Lab Project | C Backend (Min-Heap + Linked List) + Python Streamlit GUI
</div>
""", unsafe_allow_html=True)