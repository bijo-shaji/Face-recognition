import streamlit as st
import cv2
import numpy as np
import face_recognition
import os
from datetime import datetime, timedelta
import pandas as pd
from PIL import Image, ImageOps
import time
import base64
import re
import io

# ── Storage ──────────────────────────────────────────────────────────────────
DB_DIR         = "database"
REGISTERED_DIR = os.path.join(DB_DIR, "registered_faces")
UNKNOWN_DIR    = os.path.join(DB_DIR, "unknown_faces")
ALERTS_DIR     = os.path.join(DB_DIR, "spoof_alerts")

for _d in [DB_DIR, REGISTERED_DIR, UNKNOWN_DIR, ALERTS_DIR]:
    if not os.path.exists(_d):
        os.makedirs(_d)

ATTENDANCE_FILE   = os.path.join(DB_DIR, "attendance_log.csv")
CREDENTIALS_FILE  = os.path.join(DB_DIR, "student_credentials.csv")
TEACHER_CRED_FILE = os.path.join(DB_DIR, "teacher_credentials.csv")
UNKNOWN_LOG_FILE  = os.path.join(DB_DIR, "unknown_faces_log.csv")
LEAVE_FILE        = os.path.join(DB_DIR, "leave_requests.csv")

_ACOLS = ["Name", "Roll No", "Course", "Subject", "Date", "Time"]
if not os.path.exists(ATTENDANCE_FILE):
    pd.DataFrame(columns=_ACOLS).to_csv(ATTENDANCE_FILE, index=False)
else:
    _t = pd.read_csv(ATTENDANCE_FILE)
    for _c in _ACOLS:
        if _c not in _t.columns:
            _t[_c] = "N/A"
    _t[_ACOLS].to_csv(ATTENDANCE_FILE, index=False)

if not os.path.exists(CREDENTIALS_FILE):
    pd.DataFrame(columns=["Name","Roll No","Course","Password"]).to_csv(CREDENTIALS_FILE, index=False)
if not os.path.exists(TEACHER_CRED_FILE):
    pd.DataFrame(columns=["Name","Subject","Password"]).to_csv(TEACHER_CRED_FILE, index=False)
else:
    # Remove any sample/demo teachers that may have been seeded
    _tcdf = pd.read_csv(TEACHER_CRED_FILE)
    _demo = ["seema","reena","roopa","tara"]
    _tcdf = _tcdf[~_tcdf["Name"].str.lower().str.strip().isin(_demo)]
    _tcdf.to_csv(TEACHER_CRED_FILE, index=False)
if not os.path.exists(UNKNOWN_LOG_FILE):
    pd.DataFrame(columns=["DateTime","ImageFile","Student","Type"]).to_csv(UNKNOWN_LOG_FILE, index=False)
if not os.path.exists(LEAVE_FILE):
    pd.DataFrame(columns=["Roll No","Name","Course","Date","Reason","Status"]).to_csv(LEAVE_FILE, index=False)

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FaceGuard AI – Smart Attendance",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# -- CSS --
def _build_css():
    css = open("/tmp/faceguard_css.txt").read() if os.path.exists("/tmp/faceguard_css.txt") else ""
    # Embed extended component CSS inline
    extra = (
        ".hero{background:linear-gradient(135deg,rgba(17,17,42,.95),rgba(22,22,48,.9));"
        "border:1px solid rgba(79,70,229,.22);border-radius:24px;padding:2.5rem;margin-bottom:1.5rem;"
        "backdrop-filter:blur(20px);position:relative;overflow:hidden;}"
        ".scard{background:linear-gradient(135deg,rgba(17,17,42,.95),rgba(22,22,48,.9));"
        "border:1px solid rgba(79,70,229,.22);border-radius:24px;padding:1.5rem;text-align:center;"
        "transition:all .3s;margin-bottom:.5rem;backdrop-filter:blur(12px);}"
        ".scard:hover{border-color:#4f46e5;transform:translateY(-4px);box-shadow:0 12px 40px rgba(79,70,229,.2);}"
        ".scard .ico{font-size:2.2rem;margin-bottom:.6rem;display:block;}"
        ".scard .num{font-family:Syne,sans-serif;font-size:2.4rem;font-weight:800;"
        "background:linear-gradient(135deg,#4f46e5,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1.1;}"
        ".scard .lbl{color:#8892b0;font-size:.82rem;margin-top:.4rem;}"
        ".rcard{background:linear-gradient(135deg,rgba(17,17,42,.95),rgba(22,22,48,.9));"
        "border:1px solid rgba(79,70,229,.22);border-radius:24px;padding:0;overflow:hidden;"
        "transition:all .35s;margin-bottom:1rem;backdrop-filter:blur(12px);}"
        ".rcard:hover{border-color:#4f46e5;transform:translateY(-6px);box-shadow:0 20px 50px rgba(79,70,229,.3);}"
        ".rcard-img{width:100%;height:160px;object-fit:cover;opacity:.7;filter:brightness(.8) saturate(1.2);}"
        ".rcard-body{padding:1.5rem;}"
        ".rcard h3{font-family:Syne,sans-serif!important;font-size:1.25rem!important;color:#f0f4ff!important;margin:0 0 .5rem!important;font-weight:800!important;}"
        ".rcard p{font-size:.84rem!important;color:#8892b0!important;margin:0 0 .5rem!important;line-height:1.5!important;}"
        ".fcard{background:linear-gradient(135deg,rgba(17,17,42,.9),rgba(22,22,48,.8));"
        "border:1px solid rgba(79,70,229,.22);border-radius:16px;padding:1.4rem;transition:all .3s;margin-bottom:.5rem;}"
        ".fcard:hover{border-color:rgba(6,182,212,.4);transform:translateY(-2px);}"
        ".fcard .fco{font-size:2rem;margin-bottom:.8rem;display:block;}"
        ".fcard .ftl{font-family:Syne,sans-serif;font-weight:700;color:#f0f4ff;font-size:.95rem;margin-bottom:.4rem;}"
        ".fcard .fds{color:#8892b0;font-size:.8rem;line-height:1.5;}"
        ".stitle{font-family:Syne,sans-serif;font-size:1.7rem;font-weight:800;"
        "background:linear-gradient(135deg,#f0f4ff 30%,#06b6d4);"
        "-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:1.2rem;display:block;}"
        ".stitle-sm{font-family:Syne,sans-serif;font-size:1.2rem;font-weight:700;color:#f0f4ff;margin-bottom:.8rem;display:block;}"
        ".nbrand{font-family:Syne,sans-serif;font-size:1.4rem;font-weight:800;"
        "background:linear-gradient(135deg,#fff 30%,#06b6d4);"
        "-webkit-background-clip:text;-webkit-text-fill-color:transparent;}"
        ".divider{height:1px;background:rgba(79,70,229,.22);margin:1.8rem 0;}"
        ".pill{display:inline-flex;align-items:center;gap:6px;background:rgba(79,70,229,.12);"
        "border:1px solid rgba(79,70,229,.22);border-radius:50px;padding:5px 14px;"
        "font-family:DM Sans,sans-serif;font-size:.8rem;color:#c4ccf0;margin:3px;}"
        ".bok{background:rgba(16,185,129,.15);color:#6ee7b7;border:1px solid rgba(16,185,129,.35);"
        "padding:3px 12px;border-radius:20px;font-size:.78rem;font-weight:700;}"
        ".berr{background:rgba(239,68,68,.15);color:#fca5a5;border:1px solid rgba(239,68,68,.35);"
        "padding:3px 12px;border-radius:20px;font-size:.78rem;font-weight:700;}"
        ".bmid{background:rgba(245,158,11,.15);color:#fcd34d;border:1px solid rgba(245,158,11,.35);"
        "padding:3px 12px;border-radius:20px;font-size:.78rem;font-weight:700;}"
        ".attbox{background:linear-gradient(135deg,rgba(16,185,129,.12),rgba(6,182,212,.08));"
        "border:1px solid rgba(16,185,129,.35);border-radius:24px;padding:2rem;text-align:center;margin:1rem 0;}"
        ".unkbox{background:linear-gradient(135deg,rgba(239,68,68,.12),rgba(245,158,11,.06));"
        "border:1px solid rgba(239,68,68,.4);border-radius:24px;padding:2rem;text-align:center;margin:1rem 0;}"
        ".alertbox{background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.35);"
        "border-radius:16px;padding:1rem 1.5rem;margin:.5rem 0;}"
        ".hmp{background:rgba(16,185,129,.3);border-radius:8px;text-align:center;padding:8px 4px;font-size:.78rem;color:#a7f3d0;font-weight:800;}"
        ".hma{background:rgba(239,68,68,.25);border-radius:8px;text-align:center;padding:8px 4px;font-size:.78rem;color:#fca5a5;font-weight:800;}"
        ".dl-btn{display:inline-block;padding:10px 24px;background:linear-gradient(135deg,#4f46e5,#7c3aed);"
        "color:#fff;border-radius:16px;text-decoration:none;font-weight:700;font-family:Syne,sans-serif;"
        "margin-top:.5rem;box-shadow:0 4px 15px rgba(79,70,229,.3);}"
        ".timeline-item{display:flex;gap:1rem;margin-bottom:.8rem;padding:.8rem 1rem;"
        "background:rgba(17,17,42,.6);border-radius:12px;border-left:3px solid #4f46e5;align-items:flex-start;}"
    )
    return "<style>" + css + extra + "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}</style>"

st.markdown(_build_css(), unsafe_allow_html=True)


# ── Session State ─────────────────────────────────────────────────────────────
_DEF = {
    "page": "landing", "current_role": None,
    "logged_in_user": None,
    "logged_in_teacher_subject": None, "logged_in_teacher_name": None,
    "admin_authenticated": False,
    "student_reg_version": 0, "student_reg_msg": None,
    "admin_add_student_msg": None, "admin_add_student_v": 0,
    "att_feedback_msg": None, "att_feedback_type": "info",
    "cam_reset_v": 0, "adm_t_v": 0,
}
for _k, _v in _DEF.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# ── Helpers ───────────────────────────────────────────────────────────────────
def get_subjects(course):
    return (["Data Structures","Operating Systems","Computer Organization","Mathematical Foundations"]
            if course == "MCA" else
            ["Organizational Behavior","Financial Management","Marketing Research","Business Analytics"])

def csv_link(df, fname="data.csv"):
    b64 = base64.b64encode(df.to_csv(index=False).encode()).decode()
    return ('<a href="data:file/csv;base64,' + b64 + '" download="' + fname + '" '
            'style="display:inline-block;padding:10px 22px;'
            'background:linear-gradient(135deg,#4f46e5,#7c3aed);'
            'color:#fff;border-radius:10px;text-decoration:none;'
            'font-weight:700;font-family:Syne,sans-serif;margin-top:.5rem;">⬇️ Download CSV</a>')

def att_pct(df, roll, subject=None):
    roll = str(roll).strip().replace(".0","")
    my = df[df["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False) == roll]
    if subject:
        my = my[my["Subject"] == subject]
    attended = my["Date"].nunique() if not my.empty else 0
    return attended, 15, round((attended / 15) * 100, 1)

def register_student(name, roll_no, course, password, image_file):
    """Register student — used by both Student self-reg and Admin add-student."""
    if not (name and roll_no and course and password and image_file):
        return False, "Please fill all fields and upload a photo."
    if not re.match(r'^[A-Za-z]{2}\d{4}$', str(roll_no)):
        return False, "Invalid Roll No — use 2 letters + 4 digits (e.g. MC1234)."
    try:
        creds = pd.read_csv(CREDENTIALS_FILE)
        existing = [str(r).strip().lower() for r in creds["Roll No"].values]
        if str(roll_no).strip().lower() in existing:
            return False, f"Roll No {roll_no} is already registered."
        img = ImageOps.exif_transpose(Image.open(image_file)).convert("RGB")
        np_img = np.ascontiguousarray(np.array(img, dtype=np.uint8))
        encs = face_recognition.face_encodings(np_img)
        if not encs:
            return False, "No face detected. Use a clear, well-lit front-facing photo."
        pd.concat([creds,
                   pd.DataFrame([[name, roll_no, course, password]],
                                columns=["Name","Roll No","Course","Password"])],
                  ignore_index=True).to_csv(CREDENTIALS_FILE, index=False)
        s = lambda x: x.replace(" ", "_")
        img.save(os.path.join(REGISTERED_DIR, f"{s(name)}___{s(roll_no)}___{s(course)}.jpg"),
                 "JPEG", quality=95)
        st.cache_data.clear()
        return True, f"✅ {name} registered successfully!"
    except Exception as e:
        return False, f"Error: {e}"

def verify_student(roll_no, password):
    try:
        df = pd.read_csv(CREDENTIALS_FILE)
        u = df[(df["Roll No"].astype(str) == str(roll_no)) & (df["Password"].astype(str) == str(password))]
        return (True, u.iloc[0].to_dict()) if not u.empty else (False, None)
    except:
        return False, None

@st.cache_data(show_spinner="Loading Biometric Database...")
def get_registered_faces():
    enc_list, meta_list = [], []
    if not os.path.exists(REGISTERED_DIR):
        return [], []
    for fn in os.listdir(REGISTERED_DIR):
        if not fn.lower().endswith((".jpg",".jpeg",".png")):
            continue
        try:
            pil = ImageOps.exif_transpose(
                    Image.open(os.path.join(REGISTERED_DIR, fn))).convert("RGB")
            np_img = np.ascontiguousarray(np.array(pil, dtype=np.uint8))
            encs = face_recognition.face_encodings(np_img)
            if encs:
                enc_list.append(encs[0])
                base = fn.rsplit(".", 1)[0]
                if "___" in base:
                    p = base.split("___")
                    meta_list.append({"name": p[0].replace("_"," "),
                                      "roll": p[1].replace("_"," "),
                                      "course": p[2].replace("_"," ")})
                else:
                    meta_list.append({"name": base.replace("_"," "), "roll":"N/A","course":"N/A"})
        except:
            continue
    return enc_list, meta_list

def mark_attendance(meta, subject):
    df = pd.read_csv(ATTENDANCE_FILE)
    today = datetime.now().strftime("%Y-%m-%d")
    now   = datetime.now().strftime("%H:%M:%S")
    name  = meta["name"]
    roll  = str(meta["roll"]).strip().replace(".0","")
    course = meta["course"]
    dup = df[(df["Name"]==name) &
             (df["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False)==roll) &
             (df["Subject"]==subject) &
             (df["Date"]==today)]
    if dup.empty:
        new = pd.DataFrame([[name, roll, course, subject, today, now]], columns=_ACOLS)
        pd.concat([df, new], ignore_index=True).to_csv(ATTENDANCE_FILE, index=False)
        return True
    return False

def save_unknown(frame):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"unknown_{ts}.jpg"
    cv2.imwrite(os.path.join(UNKNOWN_DIR, fn), frame)
    log = pd.read_csv(UNKNOWN_LOG_FILE)
    new = pd.DataFrame([[datetime.now().strftime("%Y-%m-%d %H:%M:%S"), fn]],
                       columns=["DateTime","ImageFile"])
    pd.concat([log, new], ignore_index=True).to_csv(UNKNOWN_LOG_FILE, index=False)

def save_unknown_alert(frame, student_name="Unknown", alert_type="UNKNOWN_FACE"):
    """Save a snapshot and log it — used for unknown faces AND spoof/phone attempts."""
    ts=datetime.now().strftime("%Y%m%d_%H%M%S")
    fn=f"alert_{ts}.jpg"
    small=cv2.resize(frame,(640,480)) if frame.shape[1]>640 else frame
    cv2.imwrite(os.path.join(UNKNOWN_DIR,fn),small)
    # Ensure log file has correct columns
    try:
        log=pd.read_csv(UNKNOWN_LOG_FILE)
        if "Type" not in log.columns: log["Type"]="UNKNOWN_FACE"
        if "Student" not in log.columns: log["Student"]="Unknown"
    except:
        log=pd.DataFrame(columns=["DateTime","ImageFile","Student","Type"])
    new=pd.DataFrame([[datetime.now().strftime("%Y-%m-%d %H:%M:%S"),fn,student_name,alert_type]],
                     columns=["DateTime","ImageFile","Student","Type"])
    pd.concat([log,new],ignore_index=True).to_csv(UNKNOWN_LOG_FILE,index=False)

def is_likely_phone_screen(frame):
    """
    Heuristic phone/screen spoof detector.
    Phone screens: high brightness in center, low local std-dev, low edge variance.
    Returns True if the scene looks like someone holding a phone/screen at the camera.
    """
    try:
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        h,w=gray.shape
        cx,cy=w//2,h//2
        roi=gray[max(0,cy-80):cy+80, max(0,cx-80):cx+80]
        if roi.size==0: return False
        mean_br=float(roi.mean())
        std_br=float(roi.std())
        lap_var=float(cv2.Laplacian(gray,cv2.CV_64F).var())
        # Screen characteristics: bright, uniform, low edges
        return (mean_br>155 and std_br<40 and lap_var<130)
    except:
        return False

def navbar(back=False):
    if back:
        bc, _ = st.columns([1, 8])
        with bc:
            if st.button("← Home", key="nb_back"):
                for k in ["page","current_role","logged_in_user",
                          "logged_in_teacher_subject","logged_in_teacher_name",
                          "admin_authenticated","att_feedback_msg"]:
                    st.session_state[k] = _DEF.get(k)
                st.rerun()

def scard(ico, num, lbl, color=None):
    c = f"color:{color}!important;-webkit-text-fill-color:{color}!important;" if color else ""
    return (f'<div class="scard"><span class="ico">{ico}</span>'
            f'<div class="num" style="{c}">{num}</div>'
            f'<div class="lbl">{lbl}</div></div>')

def mini_bar_chart(data_dict, title="", color_key="#4f46e5"):
    """Render a simple inline HTML bar chart without any library."""
    if not data_dict:
        return ""
    max_val = max(data_dict.values()) or 1
    bars = ""
    for label, val in data_dict.items():
        pct = int((val / max_val) * 100)
        bars += (
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">' +
            f'<div style="width:110px;font-size:.78rem;color:#8892b0;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{label[:14]}</div>' +
            f'<div style="flex:1;background:rgba(79,70,229,.12);border-radius:6px;height:22px;overflow:hidden;">' +
            f'<div style="width:{pct}%;height:100%;background:linear-gradient(90deg,{color_key},#06b6d4);border-radius:6px;' +
            f'display:flex;align-items:center;padding-left:8px;font-size:.75rem;font-weight:700;color:#fff;">' +
            (f'{val}' if pct > 12 else '') + '</div></div>' +
            f'<div style="width:36px;font-size:.78rem;color:#f0f4ff;font-weight:700;">{val}</div></div>'
        )
    return (f'<div style="background:rgba(17,17,42,.7);border:1px solid rgba(79,70,229,.2);' +
            f'border-radius:16px;padding:1.2rem 1.5rem;margin-bottom:.5rem;">' +
            (f'<div style="font-family:Syne;font-size:.9rem;font-weight:700;color:#f0f4ff;margin-bottom:.8rem;">{title}</div>' if title else '') +
            bars + '</div>')

def donut_html(pct, label="", size=120, color="#4f46e5"):
    """Render a CSS donut / ring chart."""
    r = 45; circ = 2 * 3.14159 * r
    dash = circ * pct / 100; gap = circ - dash
    color2 = "#10b981" if pct >= 75 else ("#f59e0b" if pct >= 60 else "#ef4444")
    return (
        f'<div style="display:flex;flex-direction:column;align-items:center;gap:4px;">' +
        f'<svg width="{size}" height="{size}" viewBox="0 0 100 100">' +
        f'<circle cx="50" cy="50" r="{r}" fill="none" stroke="rgba(79,70,229,.15)" stroke-width="10"/>' +
        f'<circle cx="50" cy="50" r="{r}" fill="none" stroke="{color2}" stroke-width="10"' +
        f' stroke-dasharray="{dash:.1f} {gap:.1f}" stroke-linecap="round"' +
        f' transform="rotate(-90 50 50)"/>' +
        f'<text x="50" y="46" text-anchor="middle" font-family="Syne,sans-serif"' +
        f' font-size="16" font-weight="800" fill="{color2}">{pct}%</text>' +
        f'<text x="50" y="62" text-anchor="middle" font-family="DM Sans,sans-serif"' +
        f' font-size="9" fill="#8892b0">attendance</text>' +
        f'</svg>' +
        (f'<div style="font-size:.78rem;color:#8892b0;text-align:center;max-width:{size}px;">{label}</div>' if label else '') +
        '</div>'
    )

# ═════════════════════════════════════════════════════════════════════════════
#  LANDING PAGE  (simplified — portal cards + contact only)
# ═════════════════════════════════════════════════════════════════════════════


def page_landing():
    navbar()

    # ── HERO BANNER with campus image ────────────────────────────────────────
    st.markdown("""
    <div style="
      background-image:url('https://images.unsplash.com/photo-1562774053-701939374585?w=1600&q=80');
      background-size:cover;background-position:center 40%;
      border-radius:24px;overflow:hidden;position:relative;margin-bottom:2rem;min-height:440px;
    ">
      <div style="position:absolute;inset:0;
        background:linear-gradient(135deg,rgba(5,5,15,.93) 0%,rgba(8,8,25,.78) 100%);"></div>
      <div style="position:relative;z-index:2;padding:5rem 3rem;text-align:center;">
        <div style="display:inline-flex;align-items:center;gap:10px;
          background:rgba(79,70,229,.18);border:1px solid rgba(79,70,229,.45);
          border-radius:50px;padding:8px 22px;margin-bottom:1.8rem;">
          <span style="width:8px;height:8px;background:#10b981;border-radius:50%;display:inline-block;
            animation:pulse 2s infinite;box-shadow:0 0 8px #10b981;"></span>
          <span style="font-size:.82rem;color:#a5b4fc;font-family:DM Sans,sans-serif;
            font-weight:500;letter-spacing:2px;text-transform:uppercase;">
            AI Powered · Face Recognition · Real-Time
          </span>
        </div>
        <h1 style="font-family:Syne;font-size:3.5rem;font-weight:900;
          background:linear-gradient(135deg,#f0f4ff 30%,#06b6d4 70%);
          -webkit-background-clip:text;-webkit-text-fill-color:transparent;
          margin:0 0 .3rem;line-height:1.1;">Smart College Attendance</h1>
        <h1 style="font-family:Syne;font-size:3.5rem;font-weight:900;
          background:linear-gradient(135deg,#4f46e5,#7c3aed 60%,#06b6d4);
          -webkit-background-clip:text;-webkit-text-fill-color:transparent;
          margin:0 0 1.8rem;line-height:1.1;">Management System</h1>
        <p style="font-size:1.1rem;color:#94a3b8;max-width:640px;margin:0 auto 2.2rem;
          font-family:DM Sans;line-height:1.8;">
          Eliminate proxy attendance with real-time biometric face recognition.<br>
          Smart · Secure · Anti-Spoofing · Built for modern colleges.
        </p>
        <div>
          <span class="pill">🤖 AI Face Recognition</span>
          <span class="pill">📊 Live Analytics</span>
          <span class="pill">🔐 Role-Based Access</span>
          <span class="pill">🚨 Anti-Spoofing</span>
          <span class="pill">📱 Phone Screen Detection</span>
          <span class="pill">📅 Leave Management</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── PORTAL CARDS ─────────────────────────────────────────────────────────
    st.markdown('<span class="stitle">Choose Your Portal</span>', unsafe_allow_html=True)
    c1,c2,c3 = st.columns(3)
    portals=[
        ("https://images.unsplash.com/photo-1523050854058-8df90110c9f1?w=600&q=80",
         "👨‍🎓","Student",
         "Self-register with face photo · Mark attendance via live face scan · View subject-wise reports · Download records · Leave requests",
         "Student"),
        ("https://images.unsplash.com/photo-1509062522246-3755977927d7?w=600&q=80",
         "👩‍🏫","Teacher",
         "View class attendance · Export CSV · Attendance heatmap · Track low-attendance students · Leave request management",
         "Teacher"),
        ("https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&q=80",
         "🛡️","Admin",
         "Add students & teachers · Full analytics dashboard · Security & spoof alerts · Leave approval · System monitoring",
         "Admin"),
    ]
    _GRAD_COLORS = {
        "Student": "linear-gradient(135deg,rgba(79,70,229,.9) 0%,rgba(6,182,212,.7) 100%)",
        "Teacher": "linear-gradient(135deg,rgba(6,182,212,.9) 0%,rgba(16,185,129,.7) 100%)",
        "Admin":   "linear-gradient(135deg,rgba(124,58,237,.9) 0%,rgba(239,68,68,.6) 100%)",
    }
    _ICONS_BIG = {"Student": "🎓", "Teacher": "📚", "Admin": "🛡️"}
    for col,(img_url,ico,title,desc,role) in zip([c1,c2,c3],portals):
        with col:
            grad = _GRAD_COLORS.get(title, _GRAD_COLORS["Student"])
            big_ico = _ICONS_BIG.get(title, ico)
            st.markdown(f"""
            <div class="rcard">
              <div style="width:100%;height:170px;overflow:hidden;position:relative;
                background:{grad};">
                <div style="position:absolute;inset:0;display:flex;flex-direction:column;
                  align-items:center;justify-content:center;gap:8px;">
                  <div style="font-size:3.5rem;line-height:1;">{big_ico}</div>
                  <div style="font-family:Syne;font-size:1.4rem;font-weight:900;
                    color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.4);">{title}</div>
                </div>
              </div>
              <div class="rcard-body">
                <p style="color:#8892b0;font-size:.83rem;line-height:1.6;">{desc}</p>
              </div>
            </div>""", unsafe_allow_html=True)
            if st.button(f"Enter {title} Portal",key=f"land_{role}",use_container_width=True):
                st.session_state.page="portal"
                st.session_state.current_role=role
                st.rerun()

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # ── FEATURES GRID ─────────────────────────────────────────────────────────
    st.markdown('<span class="stitle">✨ System Features</span>', unsafe_allow_html=True)
    feats=[
        ("🤖","AI Face Recognition","Real-time biometric verification using deep-learning face encodings with 0.45 distance threshold"),
        ("🚨","Anti-Spoofing Detection","Detects phone screens & photo spoofing — captures snapshot & alerts admin immediately"),
        ("📊","Smart Analytics","Daily trends, subject-wise stats, attendance heatmaps & class comparisons with charts"),
        ("📈","Attendance Tracking","Subject-wise percentage with automatic exam eligibility status calculation"),
        ("🎯","Confidence Scoring","Shows face match confidence % after every successful biometric verification"),
        ("🔔","Security Alerts","Unknown & spoofed faces captured, logged with type and student name for admin"),
        ("📅","Leave Management","Students submit leave requests online; admin approves or rejects with one click"),
        ("📥","Export & Reports","Download full CSV attendance reports per subject or per semester"),
        ("🔐","Role-Based Access","Completely isolated portals for Students, Teachers, and Administrators"),
        ("⚡","Session Control","Attendance locked per-subject per-day to prevent duplicate entries"),
        ("🗓️","Attendance Heatmap","Visual Present/Absent colour grid per student for the last 7 days"),
        ("📱","Phone Screen Alert","Brightness & edge analysis detects phone screen spoof attempts in real-time"),
    ]
    for ri in range(0,len(feats),4):
        row=feats[ri:ri+4]
        cols=st.columns(len(row))
        for col,(ico,ttl,dsc) in zip(cols,row):
            with col:
                st.markdown(f"""<div class="fcard">
                <span class="fco">{ico}</span>
                <div class="ftl">{ttl}</div>
                <div class="fds">{dsc}</div>
                </div>""", unsafe_allow_html=True)

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # ── CONTACT US — full width single row ───────────────────────────────────
    st.markdown("""
    <div style="
      background-image:url('https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1600&q=80');
      background-size:cover;background-position:center 60%;
      border-radius:24px;overflow:hidden;position:relative;margin-bottom:1rem;
    ">
      <div style="position:absolute;inset:0;
        background:linear-gradient(135deg,rgba(5,5,15,.92) 0%,rgba(13,13,40,.85) 100%);"></div>
      <div style="position:relative;z-index:2;padding:3rem 3.5rem;">
        <h2 style="font-family:Syne;font-size:1.8rem;font-weight:900;color:#f0f4ff;
          margin:0 0 .5rem;">📞 Contact & Support</h2>
        <p style="color:#8892b0;font-family:DM Sans;font-size:.95rem;margin:0 0 2rem;max-width:600px;">
          For technical support, system queries or feature requests — contact your institution's
          IT department or the project administrator directly.
        </p>
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:1rem;">
          <div style="background:rgba(79,70,229,.12);border:1px solid rgba(79,70,229,.25);
            border-radius:16px;padding:1.2rem 1.4rem;display:flex;align-items:center;gap:12px;">
            <span style="font-size:2rem;">📧</span>
            <div>
              <div style="color:#a5b4fc;font-size:.74rem;font-family:DM Sans;margin-bottom:.2rem;">Email</div>
              <a href="mailto:admin@college.edu"
                style="color:#f0f4ff;text-decoration:none;font-weight:700;font-family:Syne;font-size:.9rem;">
                admin@college.edu</a>
            </div>
          </div>
          <div style="background:rgba(6,182,212,.1);border:1px solid rgba(6,182,212,.25);
            border-radius:16px;padding:1.2rem 1.4rem;display:flex;align-items:center;gap:12px;">
            <span style="font-size:2rem;">📍</span>
            <div>
              <div style="color:#67e8f9;font-size:.74rem;font-family:DM Sans;margin-bottom:.2rem;">Location</div>
              <div style="color:#f0f4ff;font-weight:700;font-family:Syne;font-size:.9rem;">
                Dept. of Computer Science</div>
            </div>
          </div>
          <div style="background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.25);
            border-radius:16px;padding:1.2rem 1.4rem;display:flex;align-items:center;gap:12px;">
            <span style="font-size:2rem;">🏫</span>
            <div>
              <div style="color:#6ee7b7;font-size:.74rem;font-family:DM Sans;margin-bottom:.2rem;">Programme</div>
              <div style="color:#f0f4ff;font-weight:700;font-family:Syne;font-size:.9rem;">
                MCA Final Year Project</div>
            </div>
          </div>
          <div style="background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.25);
            border-radius:16px;padding:1.2rem 1.4rem;display:flex;align-items:center;gap:12px;">
            <span style="font-size:2rem;">🕐</span>
            <div>
              <div style="color:#fcd34d;font-size:.74rem;font-family:DM Sans;margin-bottom:.2rem;">Availability</div>
              <div style="color:#f0f4ff;font-weight:700;font-family:Syne;font-size:.9rem;">
                System Online 24 / 7</div>
            </div>
          </div>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    st.markdown("""<div style="text-align:center;padding:2.5rem;color:#4a5568;font-size:.82rem;font-family:DM Sans;">
    © 2025 FaceGuard AI · AI Powered Smart Attendance Management System · MCA Final Year Project
    </div>""", unsafe_allow_html=True)



def student_login():
    navbar(back=True)
    # Full-width background banner
    st.markdown("""
    <div style="
      background-image:url('https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=1400&q=80');
      background-size:cover;background-position:center 30%;
      border-radius:20px;overflow:hidden;position:relative;
      margin-bottom:2rem;min-height:200px;">
      <div style="position:absolute;inset:0;
        background:linear-gradient(135deg,rgba(5,5,15,.88),rgba(79,70,229,.35));"></div>
      <div style="position:relative;z-index:2;padding:3rem;">
        <h1 style="font-family:Syne;font-size:2.2rem;font-weight:900;color:#fff;margin:0 0 .4rem;">
          👨‍🎓 Student Portal
        </h1>
        <p style="color:#c4ccf0;font-family:DM Sans;margin:0;">
          Register your face biometric and mark attendance in 5 seconds
        </p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    tl,tr = st.tabs(["🔑 Login","📝 Self Register"])
    with tl:
        cf, ci = st.columns([1,1])
        with cf:
            
            st.markdown("### Sign In to Your Account")
            lr = st.text_input("Roll Number", placeholder="e.g. MC1001", key="sl_roll")
            lp = st.text_input("Password", type="password", key="sl_pass")
            if st.button("🚀 Sign In", key="std_li"):
                if not lr or not lp:
                    st.error("Please enter Roll Number and Password.")
                else:
                    ok, ud = verify_student(lr, lp)
                    if ok:
                        st.session_state.logged_in_user = ud; st.rerun()
                    else:
                        st.error("❌ Invalid Roll Number or Password.")
            
        with ci:
            st.markdown("""
            <div style="
              background-image:url('https://images.unsplash.com/photo-1529390079861-591de354faf5?w=600&q=80');
              background-size:cover;background-position:center;
              border-radius:20px;overflow:hidden;height:100%;min-height:260px;
              border:1px solid rgba(79,70,229,.35);position:relative;">
              <div style="position:absolute;inset:0;
                background:linear-gradient(135deg,rgba(5,5,15,.75),rgba(79,70,229,.3));"></div>
              <div style="position:relative;z-index:2;padding:2rem;">
                <div style="font-size:3rem;margin-bottom:1rem;">🎓</div>
                <div style="font-family:Syne;font-size:1.3rem;font-weight:800;color:#fff;margin-bottom:.8rem;">
                  Student Access
                </div>
                <div style="color:#c4ccf0;font-size:.88rem;line-height:1.7;">
                  Login using your official Roll Number and the password you set during registration.
                </div>
                <div style="margin-top:1.2rem;">
                  <span class="pill">🔐 Secure Login</span>
                  <span class="pill">🤖 Face Verified</span>
                </div>
              </div>
            </div>""", unsafe_allow_html=True)

    with tr:
        if st.session_state.student_reg_msg:
            st.success(st.session_state.student_reg_msg)
            st.session_state.student_reg_msg = None
        rf, ri = st.columns([1.2, .8])
        with rf:
            
            st.markdown("### Create Your Account")
            v   = st.session_state.student_reg_version
            rn  = st.text_input("Full Name",       key=f"sn{v}", placeholder="Bijo Shaji")
            rr  = st.text_input("Roll Number",      key=f"sr{v}", placeholder="MC1001 (2 letters + 4 digits)")
            rc  = st.selectbox("Course", ["MCA","MBA"], key=f"sc{v}")
            rp  = st.text_input("Password",         type="password", key=f"sp{v}")
            rcp = st.text_input("Confirm Password", type="password", key=f"scp{v}")
            ri2 = st.file_uploader("Upload Clear Face Photo", type=["jpg","jpeg","png"], key=f"si{v}")
            if ri2:
                st.image(ri2, width=150, caption="Face Preview")
            if st.button("✅ Register Account", key="std_reg"):
                if rp != rcp: st.error("❌ Passwords do not match.")
                elif not rn.strip(): st.error("❌ Please enter your full name.")
                else:
                    ok, msg = register_student(rn.strip(), rr.strip(), rc, rp, ri2)
                    if ok:
                        st.session_state.student_reg_msg = msg
                        st.session_state.student_reg_version += 1; st.rerun()
                    else: st.error(f"❌ {msg}")
            
        with ri:
            st.markdown("""
            <div class="hero">
              <h4 style="font-family:Syne;color:#f0f4ff;margin-bottom:1rem;">📋 Registration Guide</h4>
              <ul style="color:#8892b0;line-height:2.3;padding-left:1rem;">
                <li>Use your official college Roll No</li>
                <li>Format: 2 letters + 4 digits<br><code style="color:#a5b4fc;">MC1234</code></li>
                <li>Upload a clear front-facing photo</li>
                <li>Good lighting is important</li>
                <li>No glasses or mask in photo</li>
                <li>Remember password — no reset option</li>
              </ul>
            </div>""", unsafe_allow_html=True)



def student_dashboard():
    user = st.session_state.logged_in_user
    navbar(back=True)
    roll = str(user["Roll No"]).strip().replace(".0","")
    subjects = get_subjects(user["Course"])

    # Welcome banner
    st.markdown(f"""
    <div style="
      background:linear-gradient(135deg,rgba(79,70,229,.18),rgba(6,182,212,.1));
      border:1px solid rgba(79,70,229,.3);border-radius:20px;
      padding:1.4rem 2rem;margin-bottom:1.5rem;
      display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-family:Syne;font-size:1.8rem;font-weight:900;color:#f0f4ff;">
          👋 Welcome, {user["Name"]}
        </div>
        <div style="color:#8892b0;font-size:.9rem;margin-top:.3rem;">
          Roll No: <b style="color:#f0f4ff;">{user["Roll No"]}</b> &nbsp;·&nbsp;
          Course: <b style="color:#06b6d4;">{user["Course"]}</b> &nbsp;·&nbsp;
          <span style="color:#10b981;">● Active</span>
        </div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:3rem;">🎓</div>
        <div style="color:#8892b0;font-size:.76rem;">{datetime.now().strftime("%a, %d %b %Y")}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    td, ta, tr, tlv, tp2, tlo = st.tabs([
        "🏠 Dashboard","📸 Mark Attendance",
        "📊 My Report","📅 Leave Request","👤 Profile","🚪 Logout"])

    # ── DASHBOARD ──
    with td:
        try:
            df_att = pd.read_csv(ATTENDANCE_FILE)
            tot_att = 0
            # Subject donut charts row
            st.markdown('<span class="stitle-sm">📚 Subject-wise Attendance</span>', unsafe_allow_html=True)
            dcols = st.columns(4)
            subj_data = {}
            for i, s in enumerate(subjects):
                att, tot, pct = att_pct(df_att, roll, s)
                tot_att += att
                subj_data[s] = (att, tot, pct)
                with dcols[i]:
                    st.markdown(donut_html(pct, s[:16], 140), unsafe_allow_html=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            # Summary metrics
            ov = round((tot_att / (len(subjects)*15)) * 100, 1) if subjects else 0
            ov_col = "#10b981" if ov>=75 else ("#f59e0b" if ov>=60 else "#ef4444")
            mc1,mc2,mc3,mc4 = st.columns(4)
            with mc1:
                st.markdown(f'<div class="scard"><span class="ico">📅</span><div class="num">{tot_att}</div><div class="lbl">Classes Attended</div></div>', unsafe_allow_html=True)
            with mc2:
                st.markdown(f'<div class="scard"><span class="ico">🎯</span><div class="num" style="color:{ov_col}!important;-webkit-text-fill-color:{ov_col}!important;">{ov}%</div><div class="lbl">Overall Attendance</div></div>', unsafe_allow_html=True)
            with mc3:
                eligible = sum(1 for s in subjects if subj_data[s][2]>=75)
                st.markdown(f'<div class="scard"><span class="ico">✅</span><div class="num" style="color:#10b981!important;-webkit-text-fill-color:#10b981!important;">{eligible}/{len(subjects)}</div><div class="lbl">Eligible Subjects</div></div>', unsafe_allow_html=True)
            with mc4:
                try:
                    ldf = pd.read_csv(LEAVE_FILE)
                    pend = len(ldf[(ldf["Roll No"].astype(str)==str(roll))&(ldf["Status"]=="Pending")])
                except: pend=0
                st.markdown(f'<div class="scard"><span class="ico">📅</span><div class="num">{pend}</div><div class="lbl">Pending Leaves</div></div>', unsafe_allow_html=True)

            # Low attendance alert
            low = [s for s in subjects if subj_data[s][2]<75 and subj_data[s][0]>0]
            if low:
                st.markdown(
                    '<div class="alertbox">\u26a0\ufe0f <b style="color:#fca5a5;">Low Attendance Alert!</b> ' +
                    '<span style="color:#f0f4ff;">You are below 75% in: <b>' +
                    f'{", ".join(low)}</b> — attend classes regularly to stay exam-eligible.</span></div>',
                    unsafe_allow_html=True)

            # Inline bar chart for subject attendance
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            bar_data = {s: subj_data[s][0] for s in subjects}
            st.markdown(mini_bar_chart(bar_data, "📊 Classes Attended per Subject", "#4f46e5"), unsafe_allow_html=True)

            # Recent records
            my = df_att[df_att["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False)==roll]
            if not my.empty:
                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                st.markdown('<span class="stitle-sm">🗓️ Recent Attendance Records</span>', unsafe_allow_html=True)
                r = my.sort_values("Date",ascending=False).head(8).reset_index(drop=True)
                r.index += 1
                st.dataframe(r, use_container_width=True)
        except Exception as e:
            st.info(f"No attendance data yet. Start marking attendance! ({e})")

    # ── MARK ATTENDANCE ──
    with ta:
        st.markdown('<span class="stitle-sm">📸 Biometric Face Scanner</span>', unsafe_allow_html=True)
        raw_e, raw_m = get_registered_faces()
        my_e = [e for e,m in zip(raw_e,raw_m) if str(m["roll"]).strip()==roll]
        my_m = [m for m in raw_m if str(m["roll"]).strip()==roll]

        if not my_e:
            st.error("⚠️ Biometric profile not found. Please re-register with a clear front-facing photo.")
        else:
            cs, ci2 = st.columns([1,1])
            with cs:
                sel_s = st.selectbox("📚 Select Subject", subjects)
            with ci2:
                try:
                    df_chk = pd.read_csv(ATTENDANCE_FILE)
                    today  = datetime.now().strftime("%Y-%m-%d")
                    done   = df_chk[(df_chk["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False)==roll)&
                                    (df_chk["Subject"]==sel_s)&(df_chk["Date"]==today)]
                    if not done.empty:
                        st.markdown(
                            f'<div style="background:rgba(245,158,11,.1);border:1px solid rgba(245,158,11,.35);' +
                            f'border-radius:12px;padding:.8rem 1.2rem;margin-top:1.5rem;">' +
                            f'\u26a0\ufe0f <b style="color:#fcd34d;">Already Marked</b> for <b>{sel_s}</b> today</div>',
                            unsafe_allow_html=True)
                    else:
                        st.markdown(
                            f'<div style="background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.3);' +
                            f'border-radius:12px;padding:.8rem 1.2rem;margin-top:1.5rem;">' +
                            f'\u2705 <b style="color:#6ee7b7;">Ready</b> — Not yet marked for <b>{sel_s}</b> today</div>',
                            unsafe_allow_html=True)
                except: pass

            # Feedback display
            if st.session_state.att_feedback_msg:
                msg   = st.session_state.att_feedback_msg
                ftype = st.session_state.get("att_feedback_type","info")
                if ftype=="success":
                    st.markdown(
                        f'<div class="attbox"><div style="font-size:2.5rem;">\U0001f389</div>' +
                        f'<div style="font-family:Syne;font-size:1.6rem;font-weight:800;color:#6ee7b7;">Attendance Recorded!</div>' +
                        f'<p style="color:#f0f4ff;margin-top:.5rem;">{msg}</p>' +
                        f'<p style="color:#8892b0;font-size:.85rem;">{datetime.now().strftime("%B %d, %Y at %H:%M:%S")}</p></div>',
                        unsafe_allow_html=True)
                elif ftype=="spoof":
                    st.markdown(
                        f'<div class="unkbox"><div style="font-size:2.5rem;">\U0001f4f1</div>' +
                        f'<div style="font-family:Syne;font-size:1.6rem;font-weight:800;color:#fcd34d;">PHONE SPOOF ALERT!</div>' +
                        f'<p style="color:#f0f4ff;margin-top:.5rem;">{msg}</p>' +
                        f'<p style="color:#fca5a5;font-size:.85rem;">\u26a0\ufe0f Admin notified with snapshot.</p></div>',
                        unsafe_allow_html=True)
                elif ftype=="unknown":
                    st.markdown(
                        f'<div class="unkbox"><div style="font-size:2.5rem;">\U0001f6a8</div>' +
                        f'<div style="font-family:Syne;font-size:1.6rem;font-weight:800;color:#fca5a5;">Unknown Face!</div>' +
                        f'<p style="color:#f0f4ff;margin-top:.5rem;">{msg}</p></div>',
                        unsafe_allow_html=True)
                else:
                    st.info(msg)
                st.session_state.att_feedback_msg  = None
                st.session_state.att_feedback_type = "info"

            v_key = st.session_state.cam_reset_v
            if st.toggle("🚀 Start Face Scanner (5 sec)", key=f"cam_v_{v_key}"):
                video = cv2.VideoCapture(0)
                cc1, cc2, cc3 = st.columns([1,2,1])
                with cc2: ph=st.empty(); sb=st.empty()
                with cc3: tb=st.empty(); cfb=st.empty()
                start=time.time(); result_set=False

                while st.session_state.get(f"cam_v_{v_key}",False):
                    elapsed=time.time()-start; remaining=max(0,int(5-elapsed))
                    tb.markdown(
                        f'<div class="scard"><span class="ico">\u23f1\ufe0f</span>' +
                        f'<div class="num">{remaining}s</div><div class="lbl">Remaining</div></div>',
                        unsafe_allow_html=True)
                    if elapsed>=5 or result_set: break
                    ret,frame=video.read()
                    if not ret: break

                    # Phone/screen spoof detection
                    if is_likely_phone_screen(frame):
                        sb.markdown(
                            '<div class="unkbox" style="padding:.9rem;text-align:center;">' +
                            '<div style="font-size:1.8rem;">\U0001f4f1</div>' +
                            '<b style="color:#fcd34d;">PHONE SCREEN DETECTED!</b><br>' +
                            '<span style="color:#fca5a5;font-size:.82rem;">Spoof captured & admin alerted.</span></div>',
                            unsafe_allow_html=True)
                        save_unknown_alert(frame, student_name=user["Name"], alert_type="PHONE_SCREEN_SPOOF")
                        st.session_state.att_feedback_msg = (
                            f"\U0001f4f1 Phone/screen spoof detected for {user['Name']}. Snapshot saved. Admin alerted. Access denied.")
                        st.session_state.att_feedback_type="spoof"
                        result_set=True
                        ph.image(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),use_container_width=True)
                        break

                    rgb=np.ascontiguousarray(cv2.cvtColor(cv2.resize(frame,(0,0),fx=0.25,fy=0.25),cv2.COLOR_BGR2RGB))
                    locs=face_recognition.face_locations(rgb)
                    encs=face_recognition.face_encodings(rgb,locs)
                    face_matched=False

                    for loc,enc in zip(locs,encs):
                        dists=face_recognition.face_distance(my_e,enc)
                        best=int(np.argmin(dists)) if len(dists)>0 else 0
                        dist_best=dists[best] if len(dists)>0 else 1.0
                        if dist_best<0.45:
                            conf=round((1-dist_best)*100,1); face_matched=True
                            cfb.markdown(
                                f'<div class="scard"><span class="ico">\U0001f3af</span>' +
                                f'<div class="num" style="font-size:1.5rem;color:#10b981!important;' +
                                f'-webkit-text-fill-color:#10b981!important;">{conf}%</div>' +
                                f'<div class="lbl">Confidence</div></div>',
                                unsafe_allow_html=True)
                            sb.markdown(
                                f'<div style="background:rgba(16,185,129,.12);border:1px solid rgba(16,185,129,.4);' +
                                f'border-radius:12px;padding:.8rem;text-align:center;">' +
                                f'<b style="color:#6ee7b7;">\u2705 {my_m[0]["name"]} \u2014 Matched!</b><br>' +
                                f'<span style="color:#94a3b8;font-size:.8rem;">Confidence: {conf}%</span></div>',
                                unsafe_allow_html=True)
                            if mark_attendance(my_m[0],sel_s):
                                st.session_state.att_feedback_msg=f"Attendance marked for {my_m[0]['name']} in {sel_s}! Confidence: {conf}%"
                                st.session_state.att_feedback_type="success"
                            else:
                                st.session_state.att_feedback_msg=f"Already marked for {sel_s} today."
                                st.session_state.att_feedback_type="info"
                            result_set=True; break

                    if not face_matched and locs and not result_set:
                        sb.markdown(
                            '<div class="unkbox" style="padding:.9rem;text-align:center;">' +
                            '<div style="font-size:1.8rem;">\U0001f6a8</div>' +
                            '<b style="color:#fca5a5;">Unknown Face!</b><br>' +
                            '<span style="color:#fcd34d;font-size:.82rem;">Snapshot captured & admin alerted.</span></div>',
                            unsafe_allow_html=True)
                        save_unknown_alert(frame, student_name=user["Name"]+" (portal)", alert_type="UNKNOWN_FACE")
                        st.session_state.att_feedback_msg="Unknown face detected. Access denied. Snapshot sent to admin."
                        st.session_state.att_feedback_type="unknown"; result_set=True
                    ph.image(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),use_container_width=True)
                video.release(); st.session_state.cam_reset_v+=1; st.rerun()

    # ── REPORT ──
    with tr:
        st.markdown('<span class="stitle-sm">📊 My Attendance Report</span>', unsafe_allow_html=True)
        try:
            df_att = pd.read_csv(ATTENDANCE_FILE)
            my = df_att[df_att["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False)==roll]
            if my.empty:
                st.info("No attendance records yet. Start marking attendance!")
            else:
                # Summary table
                rows=[]
                for s in subjects:
                    att,tot,pct=att_pct(df_att,roll,s)
                    status="✅ Eligible" if pct>=75 else("⚠️ At Risk" if pct>=60 else "❌ Shortage")
                    rows.append({"Subject":s,"Attended":att,"Total Classes":tot,"Percentage":f"{pct}%","Status":status})
                st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                # Donut charts per subject
                st.markdown('<span class="stitle-sm">📈 Visual Progress</span>', unsafe_allow_html=True)
                dc_cols = st.columns(4)
                for i, s in enumerate(subjects):
                    att,tot,pct=att_pct(df_att,roll,s)
                    with dc_cols[i]:
                        st.markdown(donut_html(pct,s[:16],130), unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                # Progress bars
                bar_data2 = {s: att_pct(df_att,roll,s)[0] for s in subjects}
                st.markdown(mini_bar_chart(bar_data2,"📊 Classes Attended per Subject"), unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                st.markdown('<span class="stitle-sm">🗓️ Full Attendance Log</span>', unsafe_allow_html=True)
                full=my.sort_values("Date",ascending=False).reset_index(drop=True); full.index+=1
                st.dataframe(full,use_container_width=True)
                st.markdown(csv_link(full,f"attendance_{roll}.csv"),unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error: {e}")

    # ── LEAVE REQUEST ──
    with tlv:
        st.markdown('<span class="stitle-sm">📅 Submit Leave Request</span>', unsafe_allow_html=True)
        lc1,lc2=st.columns([1.2,.8])
        with lc1:
            
            lv_date   = st.date_input("Leave Date", value=datetime.today())
            lv_reason = st.text_area("Reason for Leave",placeholder="Medical emergency, family function, etc.",height=100)
            if st.button("📤 Submit Request",key="lv_sub"):
                if not lv_reason.strip():
                    st.error("Please provide a reason.")
                else:
                    try:
                        ldf=pd.read_csv(LEAVE_FILE)
                        new_lv=pd.DataFrame([[roll,user["Name"],user["Course"],str(lv_date),lv_reason.strip(),"Pending"]],
                                            columns=["Roll No","Name","Course","Date","Reason","Status"])
                        pd.concat([ldf,new_lv],ignore_index=True).to_csv(LEAVE_FILE,index=False)
                        st.success("✅ Leave request submitted! Admin will review it.")
                    except Exception as e: st.error(f"Error: {e}")
            
        with lc2:
            st.markdown('<span class="stitle-sm">My Leave History</span>', unsafe_allow_html=True)
            try:
                ldf=pd.read_csv(LEAVE_FILE)
                my_lv=ldf[ldf["Roll No"].astype(str)==str(roll)]
                if my_lv.empty:
                    st.info("No leave requests submitted.")
                else:
                    for _,row2 in my_lv.sort_values("Date",ascending=False).iterrows():
                        badge=("bok" if row2["Status"]=="Approved" else("berr" if row2["Status"]=="Rejected" else "bmid"))
                        st.markdown(
                            f'<div style="background:rgba(17,17,42,.6);border-radius:12px;' +
                            f'border-left:3px solid #4f46e5;padding:.8rem 1rem;margin-bottom:.6rem;' +
                            f'display:flex;justify-content:space-between;align-items:flex-start;">' +
                            f'<div><div style="font-family:Syne;font-weight:700;color:#f0f4ff;font-size:.9rem;">{row2["Date"]}</div>' +
                            f'<div style="color:#8892b0;font-size:.8rem;">{str(row2["Reason"])[:55]}</div></div>' +
                            f'<span class="{badge}">{row2["Status"]}</span></div>',
                            unsafe_allow_html=True)
            except: st.info("No leave data.")

    # ── PROFILE ──
    with tp2:
        st.markdown('<span class="stitle-sm">👤 My Profile</span>', unsafe_allow_html=True)
        pp1,pp2=st.columns([1,2])
        with pp1:
            st.markdown(
                f'<div class="scard"><span class="ico">\U0001f393</span>' +
                f'<div style="font-family:Syne;font-size:1.3rem;font-weight:800;color:#f0f4ff;">{user["Name"]}</div>' +
                f'<div style="color:#8892b0;font-size:.86rem;margin-top:.4rem;">Roll: <b style="color:#f0f4ff;">{user["Roll No"]}</b></div>' +
                f'<div style="color:#8892b0;font-size:.86rem;">Course: <b style="color:#06b6d4;">{user["Course"]}</b></div>' +
                f'<br><span class="bok">Active Student</span></div>',
                unsafe_allow_html=True)
        with pp2:
            
            try:
                df_att=pd.read_csv(ATTENDANCE_FILE)
                tot_att2=sum(att_pct(df_att,roll,s)[0] for s in subjects)
                ov2=round((tot_att2/(len(subjects)*15))*100,1) if subjects else 0
            except: tot_att2=0; ov2=0
            info_rows = [
                ("👤","Full Name",user["Name"]),
                ("🔢","Roll Number",user["Roll No"]),
                ("📚","Course",user["Course"]),
                ("📖","Subjects",", ".join(subjects)),
                ("🤖","Biometric","✅ Registered"),
                ("📅","Total Attended",str(tot_att2)),
                ("🎯","Overall %",f"{ov2}%"),
            ]
            for ico2,lbl2,val2 in info_rows:
                st.markdown(
                    f'<div style="display:flex;gap:10px;align-items:center;padding:.5rem 0;' +
                    f'border-bottom:1px solid rgba(79,70,229,.1);">' +
                    f'<span style="font-size:1.1rem;width:24px;">{ico2}</span>' +
                    f'<span style="color:#8892b0;font-size:.84rem;width:100px;">{lbl2}</span>' +
                    f'<span style="color:#f0f4ff;font-size:.88rem;font-weight:600;">{val2}</span></div>',
                    unsafe_allow_html=True)
            

    # ── LOGOUT ──
    with tlo:
        st.markdown(
            '<div class="hero" style="text-align:center;padding:3rem;">' +
            '<div style="font-size:5rem;">\U0001f44b</div>' +
            '<h3 style="font-family:Syne;color:#f0f4ff;">Ready to Leave?</h3>' +
            '<p style="color:#8892b0;">You will be returned to the home screen.</p></div>',
            unsafe_allow_html=True)
        if st.button("🚪 Sign Out",key="std_lo"):
            st.session_state.logged_in_user=None
            st.session_state.current_role=None
            st.session_state.page="landing"; st.rerun()


def teacher_login():
    navbar(back=True)
    st.markdown("""
    <div style="
      background-image:url('https://images.unsplash.com/photo-1509062522246-3755977927d7?w=1400&q=80');background-size:cover;background-position:center 25%;
      border-radius:20px;overflow:hidden;position:relative;
      margin-bottom:2rem;min-height:200px;
    ">
      <div style="position:absolute;inset:0;
        background:linear-gradient(135deg,rgba(5,5,15,.88),rgba(6,182,212,.25));"></div>
      <div style="position:relative;z-index:2;padding:3rem 3rem;">
        <h1 style="font-family:Syne;font-size:2.2rem;font-weight:900;color:#fff;margin:0 0 .4rem;">
          👩‍🏫 Teacher Portal
        </h1>
        <p style="color:#c4ccf0;font-family:DM Sans;margin:0;">
          Faculty access — view attendance records, heatmaps & manage your class
        </p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    cf, ci = st.columns([1,1])
    with cf:
        
        st.markdown("### Faculty Sign In")
        tn = st.text_input("Teacher Name", key="tch_name", placeholder="Enter your full name")
        tp = st.text_input("Password", type="password", key="tch_pass", placeholder="Enter password")
        if st.button("🚀 Sign In as Teacher"):
            if not tn.strip() or not tp:
                st.error("Please enter your name and password.")
            else:
                try:
                    df_t = pd.read_csv(TEACHER_CRED_FILE)
                    m = df_t[(df_t["Name"].str.strip().str.lower() == tn.strip().lower()) &
                             (df_t["Password"].astype(str) == str(tp))]
                    if not m.empty:
                        st.session_state.logged_in_teacher_subject = m.iloc[0]["Subject"]
                        st.session_state.logged_in_teacher_name    = m.iloc[0]["Name"]
                        st.rerun()
                    else:
                        st.error("❌ Invalid name or password. Contact admin.")
                except Exception as e:
                    st.error(f"Login error: {e}")
        
    with ci:
        st.markdown("""
        <div style="
          background-image:url('https://images.unsplash.com/photo-1580582932707-520aed937b7b?w=600&q=80');
          background-size:cover;background-position:center;
          border-radius:20px;overflow:hidden;height:100%;min-height:260px;
          border:1px solid rgba(6,182,212,.35);position:relative;">
          <div style="position:absolute;inset:0;
            background:linear-gradient(135deg,rgba(5,5,15,.75),rgba(6,182,212,.25));"></div>
          <div style="position:relative;z-index:2;padding:2rem;">
            <div style="font-size:3rem;margin-bottom:1rem;">👩‍🏫</div>
            <div style="font-family:Syne;font-size:1.3rem;font-weight:800;color:#fff;margin-bottom:.8rem;">
              Faculty Access
            </div>
            <div style="color:#c4ccf0;font-size:.88rem;line-height:1.7;">
              Login with your name and password.<br>
              Your assigned subject is automatically loaded.<br>
              Only admin-registered teachers can login.
            </div>
          </div>
        </div>""", unsafe_allow_html=True)



def teacher_dashboard():
    navbar(back=True)
    subj = st.session_state.logged_in_teacher_subject
    name = st.session_state.logged_in_teacher_name

    st.markdown(f"""
    <div style="
      background:linear-gradient(135deg,rgba(6,182,212,.15),rgba(79,70,229,.1));
      border:1px solid rgba(6,182,212,.3);border-radius:20px;
      padding:1.4rem 2rem;margin-bottom:1.5rem;
      display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-family:Syne;font-size:1.8rem;font-weight:900;color:#f0f4ff;">
          👩‍🏫 Prof. {name}
        </div>
        <div style="color:#8892b0;font-size:.9rem;margin-top:.3rem;">
          Subject: <b style="color:#06b6d4;">{subj}</b> &nbsp;·&nbsp;
          <span style="color:#10b981;">● Faculty Access</span>
        </div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:3rem;">📚</div>
        <div style="color:#8892b0;font-size:.76rem;">{datetime.now().strftime("%a, %d %b %Y")}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    t1,t2,t3,t4,t5,tlv_t,tlo = st.tabs([
        "🏠 Dashboard","📋 Records","⚠️ Low Attendance",
        "🗓️ Heatmap","📥 Export","📅 Leave Requests","🚪 Logout"])

    # ── Teacher Dashboard ──
    with t1:
        try:
            df    = pd.read_csv(ATTENDANCE_FILE)
            df_s  = df[df["Subject"]==subj]
            creds = pd.read_csv(CREDENTIALS_FILE)
            today = datetime.now().strftime("%Y-%m-%d")
            tp    = df_s[df_s["Date"]==today]["Name"].nunique()
            ts_c  = len(creds)

            # Stat cards
            dc1,dc2,dc3,dc4 = st.columns(4)
            with dc1: st.markdown(scard("👥",ts_c,"Total Students"),unsafe_allow_html=True)
            with dc2: st.markdown(scard("✅",tp,"Present Today","#10b981"),unsafe_allow_html=True)
            with dc3: st.markdown(scard("❌",ts_c-tp,"Absent Today","#ef4444"),unsafe_allow_html=True)
            with dc4:
                total_r=len(df_s.dropna(subset=["Name"]))
                st.markdown(scard("📊",total_r,"Total Records"),unsafe_allow_html=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            # Subject attendance chart per student
            if not df_s.empty and not creds.empty:
                st.markdown('<span class="stitle-sm">📊 Student-wise Attendance Overview</span>', unsafe_allow_html=True)
                bar_data3 = {}
                for _,stu in creds.iterrows():
                    r2=str(stu["Roll No"]).strip().replace(".0","")
                    att,_tot,pct=att_pct(df_s,r2)
                    bar_data3[stu["Name"][:16]] = att
                st.markdown(mini_bar_chart(bar_data3,"Classes Attended per Student","#06b6d4"), unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            # Daily attendance trend last 7 days
            if not df_s.empty:
                st.markdown('<span class="stitle-sm">📈 Daily Attendance (Last 7 Days)</span>', unsafe_allow_html=True)
                df_s2 = df_s.copy()
                df_s2["Date"] = pd.to_datetime(df_s2["Date"],errors="coerce")
                last7 = df_s2[df_s2["Date"]>=(datetime.now()-timedelta(days=7))]
                if not last7.empty:
                    daily = last7.groupby("Date")["Name"].nunique().reset_index()
                    daily.columns=["Date","Present"]
                    st.line_chart(daily.set_index("Date")["Present"],use_container_width=True,height=180)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                st.markdown('<span class="stitle-sm">🗓️ Recent Attendance Records</span>', unsafe_allow_html=True)
                recent=df_s.sort_values("Date",ascending=False).head(10).reset_index(drop=True); recent.index+=1
                st.dataframe(recent,use_container_width=True)
        except: st.info("No data yet.")

    # ── Records ──
    with t2:
        st.markdown('<span class="stitle-sm">📋 All Attendance Records</span>', unsafe_allow_html=True)
        try:
            df   = pd.read_csv(ATTENDANCE_FILE)
            df_s = df[df["Subject"]==subj].sort_values(["Date","Time"],ascending=False).reset_index(drop=True)
            df_s.index += 1
            fc, _ = st.columns([1,2])
            with fc: fd=st.date_input("Filter by Date",value=None,key="tch_fd")
            if fd: df_s=df_s[df_s["Date"]==str(fd)]
            if df_s.empty: st.info("No records.")
            else: st.dataframe(df_s,use_container_width=True)
        except: st.info("No records.")

    # ── Low Attendance ──
    with t3:
        st.markdown('<span class="stitle-sm">⚠️ Low Attendance Students</span>', unsafe_allow_html=True)
        try:
            df    = pd.read_csv(ATTENDANCE_FILE)
            df_s  = df[df["Subject"]==subj]
            creds = pd.read_csv(CREDENTIALS_FILE)
            rows  = []
            for _,stu in creds.iterrows():
                r2=str(stu["Roll No"]).strip().replace(".0","")
                att,tot,pct=att_pct(df_s,r2)
                st2="✅ OK" if pct>=75 else("⚠️ At Risk" if pct>=60 else "❌ Danger")
                rows.append({"Name":stu["Name"],"Roll No":stu["Roll No"],"Attended":att,"Total":tot,"Percentage":f"{pct}%","Status":st2})
            if rows:
                res=pd.DataFrame(rows)

                # Donut charts for low students
                low_students=[r for r in rows if float(r["Percentage"].replace("%",""))<75]
                if low_students:
                    st.warning(f"⚠️ {len(low_students)} student(s) below 75% in {subj}")
                    nc=min(4,len(low_students))
                    dcols=st.columns(nc)
                    for i2,ls in enumerate(low_students[:nc]):
                        with dcols[i2]:
                            pct2=float(ls["Percentage"].replace("%",""))
                            st.markdown(donut_html(pct2,ls["Name"][:14],120),unsafe_allow_html=True)
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                else:
                    st.success("🎉 All students are above 75%!")
                st.markdown("**All Students:**")
                st.dataframe(res,use_container_width=True,hide_index=True)
        except: st.info("No data.")

    # ── Heatmap ──
    with t4:
        st.markdown('<span class="stitle-sm">🗓️ Attendance Heatmap (Last 7 Days)</span>', unsafe_allow_html=True)
        try:
            df    = pd.read_csv(ATTENDANCE_FILE)
            df_s  = df[df["Subject"]==subj]
            creds = pd.read_csv(CREDENTIALS_FILE)
            dates = sorted(df_s["Date"].dropna().unique())[-7:]
            if not dates: st.info("Not enough data.")
            else:
                hdr=st.columns([2]+[1]*len(dates))
                with hdr[0]: st.markdown("**Student**")
                for i,d in enumerate(dates):
                    with hdr[i+1]: st.markdown(f"**{d[-5:]}**")
                for _,stu in creds.iterrows():
                    r2    = str(stu["Roll No"]).strip().replace(".0","")
                    rdata = df_s[df_s["Roll No"].astype(str).str.strip().str.replace(".0","",regex=False)==r2]
                    rcols = st.columns([2]+[1]*len(dates))
                    with rcols[0]: st.write(stu["Name"][:14])
                    for i,d in enumerate(dates):
                        with rcols[i+1]:
                            p=not rdata[rdata["Date"]==d].empty
                            st.markdown(f'<div class="{"hmp" if p else "hma"}">{"P" if p else "A"}</div>',unsafe_allow_html=True)
        except: st.info("No data for heatmap.")

    # ── Export ──
    with t5:
        st.markdown('<span class="stitle-sm">📥 Export Attendance Data</span>', unsafe_allow_html=True)
        try:
            df   = pd.read_csv(ATTENDANCE_FILE)
            df_s = df[df["Subject"]==subj].sort_values(["Date","Time"],ascending=False)
            if df_s.empty: st.info("No records to export.")
            else:
                st.dataframe(df_s.reset_index(drop=True),use_container_width=True)
                st.markdown(csv_link(df_s,f"{subj.replace(chr(32),'_')}_attendance.csv"),unsafe_allow_html=True)
        except: st.info("No data.")

    # ── Leave Requests ──
    with tlv_t:
        st.markdown('<span class="stitle-sm">📅 Student Leave Requests</span>', unsafe_allow_html=True)
        try:
            ldf=pd.read_csv(LEAVE_FILE)
            pending=ldf[ldf["Status"]=="Pending"]
            if pending.empty: st.success("No pending leave requests.")
            else:
                st.warning(f"{len(pending)} pending request(s)")
                st.dataframe(pending[["Name","Roll No","Course","Date","Reason"]],use_container_width=True,hide_index=True)
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.markdown("**All Requests:**")
            st.dataframe(ldf.sort_values("Date",ascending=False).reset_index(drop=True),use_container_width=True,hide_index=True)
        except: st.info("No leave data.")

    # ── Logout ──
    with tlo:
        st.markdown(
            '<div class="hero" style="text-align:center;padding:3rem;">' +
            '<div style="font-size:5rem;">\U0001f44b</div>' +
            '<h3 style="font-family:Syne;color:#f0f4ff;">Sign Out</h3></div>',
            unsafe_allow_html=True)
        if st.button("🚪 Sign Out",key="tch_lo"):
            st.session_state.logged_in_teacher_subject=None
            st.session_state.logged_in_teacher_name=None
            st.session_state.current_role=None
            st.session_state.page="landing"; st.rerun()


def admin_login():
    navbar(back=True)
    st.markdown("""
    <div style="
      background-image:url('https://images.unsplash.com/photo-1497366216548-37526070297c?w=1400&q=80');background-size:cover;background-position:center 30%;
      border-radius:20px;overflow:hidden;position:relative;
      margin-bottom:2rem;min-height:200px;
    ">
      <div style="position:absolute;inset:0;
        background:linear-gradient(135deg,rgba(5,5,15,.90),rgba(124,58,237,.3));"></div>
      <div style="position:relative;z-index:2;padding:3rem 3rem;">
        <h1 style="font-family:Syne;font-size:2.2rem;font-weight:900;color:#fff;margin:0 0 .4rem;">
          🛡️ Admin Control Panel
        </h1>
        <p style="color:#c4ccf0;font-family:DM Sans;margin:0;">
          Secure administrative access — full system control
        </p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    cf, ci = st.columns([1, 1])
    with cf:
        
        st.markdown("### Admin Sign In")
        au = st.text_input("Admin Username", key="adm_u", placeholder="Enter username")
        ap = st.text_input("Admin Password", type="password", key="adm_p", placeholder="Enter password")
        if st.button("🔐 Access Admin Panel"):
            if au == "admin" and ap == "admin123":
                st.session_state.admin_authenticated = True; st.rerun()
            else:
                st.error("❌ Invalid credentials")
        
    with ci:
        st.markdown("""
        <div style="
          background-image:url('https://images.unsplash.com/photo-1551434678-e076c223a692?w=600&q=80');
          background-size:cover;background-position:center;
          border-radius:20px;overflow:hidden;height:100%;min-height:260px;
          border:1px solid rgba(124,58,237,.4);position:relative;">
          <div style="position:absolute;inset:0;
            background:linear-gradient(135deg,rgba(5,5,15,.75),rgba(124,58,237,.3));"></div>
          <div style="position:relative;z-index:2;padding:2rem;">
            <div style="font-size:3rem;margin-bottom:1rem;">🛡️</div>
            <div style="font-family:Syne;font-size:1.3rem;font-weight:800;color:#fff;margin-bottom:.8rem;">
              Secure Admin Area
            </div>
            <div style="color:#c4ccf0;font-size:.88rem;line-height:1.7;">
              Full system access — student management, teacher management,
              security alerts, analytics, and leave approvals.
            </div>
            <div style="margin-top:1.2rem;">
              <span class="pill">🔐 Encrypted Access</span>
              <span class="pill">📊 Full Analytics</span>
            </div>
          </div>
        </div>""", unsafe_allow_html=True)



def admin_dashboard():
    navbar(back=True)

    # Count alerts & pending leaves
    try:
        unk_count  = len(pd.read_csv(UNKNOWN_LOG_FILE).dropna(subset=["DateTime"]))
        ldf_tmp    = pd.read_csv(LEAVE_FILE)
        leave_pend = len(ldf_tmp[ldf_tmp["Status"]=="Pending"])
    except: unk_count=0; leave_pend=0

    st.markdown(f"""
    <div style="
      background:linear-gradient(135deg,rgba(124,58,237,.18),rgba(79,70,229,.12));
      border:1px solid rgba(124,58,237,.35);border-radius:20px;
      padding:1.4rem 2rem;margin-bottom:1.5rem;
      display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-family:Syne;font-size:1.8rem;font-weight:900;color:#f0f4ff;">
          🛡️ Admin Control Panel
        </div>
        <div style="color:#8892b0;font-size:.9rem;margin-top:.3rem;">
          Full System Access · FaceGuard AI &nbsp;·&nbsp;
          <span style="color:#10b981;">● System Online</span>
        </div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:2.5rem;">⚙️</div>
        <div style="color:#8892b0;font-size:.76rem;">{datetime.now().strftime("%a, %d %b %Y %H:%M")}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    t1,t2,t3,t4,t5,tlv_adm,tlo = st.tabs([
        "🏠 Dashboard","👥 Students","👩‍🏫 Teachers",
        "📊 Analytics","🚨 Security Alerts","📅 Leave Mgmt","🚪 Logout"])

    # ── Admin Dashboard ──
    with t1:
        try:
            creds = pd.read_csv(CREDENTIALS_FILE)
            tch   = pd.read_csv(TEACHER_CRED_FILE)
            att   = pd.read_csv(ATTENDANCE_FILE)
            today = datetime.now().strftime("%Y-%m-%d")
            tp    = att[att["Date"]==today]["Name"].nunique()
            total_r = len(att.dropna(subset=["Name"]))

            mc1,mc2,mc3,mc4 = st.columns(4)
            with mc1: st.markdown(scard("👨‍🎓",len(creds),"Total Students"),unsafe_allow_html=True)
            with mc2: st.markdown(scard("👩‍🏫",len(tch),"Teachers"),unsafe_allow_html=True)
            with mc3: st.markdown(scard("✅",tp,"Present Today","#10b981"),unsafe_allow_html=True)
            with mc4: st.markdown(scard("📋",total_r,"Total Records"),unsafe_allow_html=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            mc5,mc6,mc7,mc8 = st.columns(4)
            with mc5: st.markdown(scard("🚨",unk_count,"Security Alerts","#ef4444"),unsafe_allow_html=True)
            with mc6: st.markdown(scard("📅",leave_pend,"Pending Leaves","#f59e0b"),unsafe_allow_html=True)
            with mc7:
                try:
                    week_ago=(datetime.now()-timedelta(days=7)).strftime("%Y-%m-%d")
                    wk=att[att["Date"]>=week_ago]["Name"].nunique()
                except: wk=0
                st.markdown(scard("📈",wk,"Active This Week"),unsafe_allow_html=True)
            with mc8:
                absent_today = len(creds) - tp
                st.markdown(scard("❌",absent_today,"Absent Today","#ef4444"),unsafe_allow_html=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

            # Charts row
            ch1, ch2 = st.columns(2)
            with ch1:
                # Attendance per subject bar chart
                att_clean = att.dropna(subset=["Name","Subject"])
                if not att_clean.empty:
                    sc_data = att_clean.groupby("Subject")["Name"].count().to_dict()
                    st.markdown(mini_bar_chart(sc_data,"📚 Records per Subject","#4f46e5"),unsafe_allow_html=True)
            with ch2:
                # Per student overall attendance donuts (top 4)
                if not att_clean.empty and not creds.empty:
                    st.markdown('<span class="stitle-sm">🎯 Student Attendance Overview</span>', unsafe_allow_html=True)
                    dn_cols = st.columns(4)
                    for idx3, (_, stu) in enumerate(creds.head(4).iterrows()):
                        r2=str(stu["Roll No"]).strip().replace(".0","")
                        subjs=get_subjects(stu["Course"])
                        tot3=sum(att_pct(att_clean[att_clean["Subject"]==s],r2)[0] for s in subjs)
                        ov3=round((tot3/(len(subjs)*15))*100,1) if subjs else 0
                        with dn_cols[idx3]:
                            st.markdown(donut_html(ov3,stu["Name"][:12],110),unsafe_allow_html=True)

            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.markdown('<span class="stitle-sm">📋 Recent Attendance Log</span>', unsafe_allow_html=True)
            sh = att.dropna(subset=["Name"]).sort_values(["Date","Time"],ascending=False).head(15).reset_index(drop=True)
            sh.index += 1
            st.dataframe(sh,use_container_width=True)
        except: st.info("System initializing...")

    # ── Students ──
    with t2:
        ta1,ta2 = st.tabs(["➕ Add Student","📋 View / Delete"])
        with ta1:
            st.markdown('<span class="stitle-sm">➕ Add Student (Admin)</span>', unsafe_allow_html=True)
            if st.session_state.admin_add_student_msg:
                st.success(st.session_state.admin_add_student_msg)
                st.session_state.admin_add_student_msg=None
            av=st.session_state.admin_add_student_v
            a_name  = st.text_input("Student Full Name",key=f"aas_n{av}",placeholder="Bijo Shaji")
            a_roll  = st.text_input("Roll Number",key=f"aas_r{av}",placeholder="MC1001")
            a_course= st.selectbox("Course",["MCA","MBA"],key=f"aas_c{av}")
            a_pass  = st.text_input("Set Password",type="password",key=f"aas_p{av}")
            a_img   = st.file_uploader("Upload Face Photo",type=["jpg","jpeg","png"],key=f"aas_i{av}")
            if a_img: st.image(a_img,width=150,caption="Preview")
            if st.button("✅ Add Student",key=f"aas_b{av}"):
                if not a_pass: st.error("Please set a password.")
                else:
                    ok,msg=register_student(a_name.strip(),a_roll.strip(),a_course,a_pass,a_img)
                    if ok:
                        st.session_state.admin_add_student_msg=msg
                        st.session_state.admin_add_student_v+=1; st.rerun()
                    else: st.error(f"❌ {msg}")
        with ta2:
            st.markdown('<span class="stitle-sm">📋 Student Database</span>', unsafe_allow_html=True)
            try:
                df=pd.read_csv(CREDENTIALS_FILE)
                if df.empty: st.info("No students registered yet.")
                else:
                    vd=df[["Name","Roll No","Course"]].reset_index(drop=True); vd.index+=1
                    st.dataframe(vd,use_container_width=True)
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                    rd=st.selectbox("Select Roll No to Remove",df["Roll No"].tolist(),key="adm_del")
                    if st.button("❌ Remove Permanently",type="primary",key="adm_del_btn"):
                        df=df[df["Roll No"]!=rd]; df.to_csv(CREDENTIALS_FILE,index=False)
                        for fn in os.listdir(REGISTERED_DIR):
                            if str(rd).replace(" ","_") in fn:
                                try: os.remove(os.path.join(REGISTERED_DIR,fn))
                                except: pass
                        st.cache_data.clear(); st.success(f"Student {rd} removed."); st.rerun()
            except: st.info("No students.")

    # ── Teachers ──
    with t3:
        tt1,tt2 = st.tabs(["➕ Add Teacher","📋 View / Remove"])
        with tt1:
            st.markdown('<span class="stitle-sm">➕ Add Teacher</span>', unsafe_allow_html=True)
            if "adm_t_v" not in st.session_state: st.session_state.adm_t_v=0
            v=st.session_state.adm_t_v
            tn=st.text_input("Teacher Full Name",key=f"atn{v}",placeholder="Enter teacher name")
            ts=st.selectbox("Assign Subject",[
                "Data Structures","Operating Systems","Computer Organization","Mathematical Foundations",
                "Organizational Behavior","Financial Management","Marketing Research","Business Analytics"
            ],key=f"ats{v}")
            tp=st.text_input("Set Password",type="password",key=f"atp{v}")
            if st.button("✅ Create Teacher Account",key=f"atb{v}"):
                if tn.strip() and tp:
                    try:
                        df_t=pd.read_csv(TEACHER_CRED_FILE)
                        dup=df_t[(df_t["Name"].str.strip().str.lower()==tn.strip().lower())&(df_t["Subject"]==ts)]
                        if not dup.empty: st.error(f"Teacher {tn} already has {ts} assigned.")
                        else:
                            pd.concat([df_t,pd.DataFrame([[tn.strip(),ts,tp]],columns=["Name","Subject","Password"])]).to_csv(TEACHER_CRED_FILE,index=False)
                            st.success(f"✅ Teacher {tn} added for {ts}!")
                            st.session_state.adm_t_v+=1; st.rerun()
                    except Exception as e: st.error(f"Error: {e}")
                else: st.error("Please fill all fields.")
        with tt2:
            st.markdown('<span class="stitle-sm">📋 Teacher Roster</span>', unsafe_allow_html=True)
            try:
                df_t=pd.read_csv(TEACHER_CRED_FILE)
                if df_t.empty: st.info("No teachers added yet. Use the Add Teacher tab.")
                else:
                    vt=df_t[["Name","Subject"]].reset_index(drop=True); vt.index+=1
                    st.dataframe(vt,use_container_width=True)
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                    t_rem=st.selectbox("Select Teacher",[f"{r['Name']} ({r['Subject']})" for _,r in df_t.iterrows()])
                    if st.button("🗑️ Revoke Access",type="primary"):
                        n,s=t_rem.rsplit(" (",1); s=s.rstrip(")")
                        df_t=df_t[~((df_t["Name"]==n)&(df_t["Subject"]==s))]
                        df_t.to_csv(TEACHER_CRED_FILE,index=False); st.success("Access revoked."); st.rerun()
            except: st.info("No teachers configured.")

    # ── Analytics ──
    with t4:
        st.markdown('<span class="stitle-sm">📊 Analytics Dashboard</span>', unsafe_allow_html=True)
        try:
            df    = pd.read_csv(ATTENDANCE_FILE).dropna(subset=["Name"])
            creds = pd.read_csv(CREDENTIALS_FILE)
            if df.empty: st.info("No attendance data yet.")
            else:
                # Metric cards
                am1,am2,am3 = st.columns(3)
                with am1: st.markdown(scard("📊",len(df),"Total Attendance Records"),unsafe_allow_html=True)
                with am2:
                    today_c=len(df[df["Date"]==datetime.now().strftime("%Y-%m-%d")])
                    st.markdown(scard("📅",today_c,"Today's Records","#10b981"),unsafe_allow_html=True)
                with am3:
                    unique_stu=df["Name"].nunique()
                    st.markdown(scard("👥",unique_stu,"Active Students","#06b6d4"),unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

                # Daily trend
                df["Date2"] = pd.to_datetime(df["Date"],errors="coerce")
                last14=df[df["Date2"]>=(datetime.now()-timedelta(days=14))]
                if not last14.empty:
                    st.markdown('<span class="stitle-sm">📈 Daily Attendance Trend (14 Days)</span>', unsafe_allow_html=True)
                    daily=last14.groupby("Date2")["Name"].nunique().reset_index()
                    daily.columns=["Date","Count"]
                    st.line_chart(daily.set_index("Date")["Count"],use_container_width=True,height=200)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

                # Subject bar chart
                sc_counts=df.groupby("Subject")["Name"].count().to_dict()
                st.markdown(mini_bar_chart(sc_counts,"📚 Total Attendance per Subject","#7c3aed"),unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

                # Top students
                st.markdown('<span class="stitle-sm">🏆 Top 5 Most Punctual Students</span>', unsafe_allow_html=True)
                top_stu=df.groupby("Name")["Date"].nunique().sort_values(ascending=False).head(5).reset_index()
                top_stu.columns=["Student","Days Present"]
                tc=st.columns(min(5,len(top_stu)))
                for ix,(_, row5) in enumerate(top_stu.iterrows()):
                    with tc[ix]:
                        pct5=round((row5["Days Present"]/(4*15))*100,1)
                        st.markdown(donut_html(min(pct5,100),row5["Student"][:14],110),unsafe_allow_html=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

                # Students below 75%
                st.markdown('<span class="stitle-sm">⚠️ Students Below 75% (Any Subject)</span>', unsafe_allow_html=True)
                rows=[]
                for _,stu in creds.iterrows():
                    r2=str(stu["Roll No"]).strip().replace(".0","")
                    for s in get_subjects(stu["Course"]):
                        att,tot,pct=att_pct(df[df["Subject"]==s],r2)
                        if pct<75 and att>0:
                            rows.append({"Student":stu["Name"],"Roll":stu["Roll No"],"Subject":s,"Attendance":f"{pct}%"})
                if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
                else: st.success("✅ All students above 75% in all subjects!")
        except Exception as e: st.info(f"No analytics data yet.")

    # ── Security Alerts ──
    with t5:
        st.markdown('<span class="stitle-sm">🚨 Security Alerts & Unknown Faces</span>', unsafe_allow_html=True)
        try:
            unk=pd.read_csv(UNKNOWN_LOG_FILE)
            if "Type"    not in unk.columns: unk["Type"]    = "UNKNOWN_FACE"
            if "Student" not in unk.columns: unk["Student"] = "Unknown"
            unk=unk.dropna(subset=["DateTime"])
            if unk.empty:
                st.success("✅ No security alerts recorded. System is clean.")
            else:
                phone_al  =unk[unk["Type"]=="PHONE_SCREEN_SPOOF"]
                unknown_al=unk[unk["Type"]=="UNKNOWN_FACE"]

                ac1,ac2,ac3=st.columns(3)
                with ac1: st.markdown(scard("🚨",len(unk),"Total Alerts","#ef4444"),unsafe_allow_html=True)
                with ac2: st.markdown(scard("📱",len(phone_al),"Phone Spoofs","#f59e0b"),unsafe_allow_html=True)
                with ac3: st.markdown(scard("👤",len(unknown_al),"Unknown Faces","#ef4444"),unsafe_allow_html=True)

                if not phone_al.empty:
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                    st.markdown(
                        f'<div class="alertbox">\U0001f4f1 ' +
                        f'<b style="color:#fcd34d;">{len(phone_al)} PHONE SCREEN SPOOF ATTEMPT(S)</b><br>' +
                        f'<span style="color:#f0f4ff;font-size:.88rem;">These students attempted to use a phone screen to bypass face recognition. Each attempt was captured.</span></div>',
                        unsafe_allow_html=True)
                    st.dataframe(phone_al[["DateTime","Student","ImageFile"]].reset_index(drop=True),use_container_width=True,hide_index=True)

                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                st.markdown('<span class="stitle-sm">📋 All Security Events</span>', unsafe_allow_html=True)
                unk_disp=unk.sort_values("DateTime",ascending=False).reset_index(drop=True); unk_disp.index+=1
                st.dataframe(unk_disp,use_container_width=True)

                files=sorted([f for f in os.listdir(UNKNOWN_DIR) if f.endswith(".jpg")],reverse=True)
                if files:
                    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                    st.markdown('<span class="stitle-sm">📸 Captured Snapshots (Latest 8)</span>', unsafe_allow_html=True)
                    icols=st.columns(4)
                    for i,fn in enumerate(files[:8]):
                        with icols[i%4]:
                            try:
                                match=unk[unk["ImageFile"]==fn]
                                if not match.empty:
                                    atype=match.iloc[0]["Type"]; student=match.iloc[0]["Student"]
                                    cap=f"{'📱 SPOOF' if atype=='PHONE_SCREEN_SPOOF' else '🚨 UNKNOWN'} — {student[:18]}"
                                    bc="#f59e0b" if atype=="PHONE_SCREEN_SPOOF" else "#ef4444"
                                else: cap=fn; bc="#ef4444"
                                st.markdown(f'<div style="border:2px solid {bc};border-radius:12px;overflow:hidden;">',unsafe_allow_html=True)
                                st.image(os.path.join(UNKNOWN_DIR,fn),use_container_width=True)
                                st.markdown(f'<div style="background:rgba(5,5,15,.9);padding:4px 8px;font-size:.72rem;color:#f0f4ff;text-align:center;">{cap}</div></div>',unsafe_allow_html=True)
                            except: st.write(fn)
        except Exception as e: st.info(f"No security alerts. ({e})")

    # ── Leave Management ──
    with tlv_adm:
        st.markdown('<span class="stitle-sm">📅 Leave Request Management</span>', unsafe_allow_html=True)
        try:
            ldf=pd.read_csv(LEAVE_FILE)
            if ldf.empty: st.info("No leave requests submitted yet.")
            else:
                pending=ldf[ldf["Status"]=="Pending"]
                if not pending.empty:
                    st.warning(f"⚠️ {len(pending)} pending leave request(s):")
                    for idx2,row3 in pending.iterrows():
                        lc1,lc2,lc3=st.columns([4,1,1])
                        with lc1:
                            st.markdown(
                                f'<div style="background:rgba(17,17,42,.6);border-radius:12px;' +
                                f'border-left:3px solid #4f46e5;padding:.8rem 1rem;">' +
                                f'<div style="font-family:Syne;font-weight:700;color:#f0f4ff;">{row3["Name"]} <span style="color:#8892b0;font-size:.82rem;">({row3["Roll No"]} · {row3["Course"]})</span></div>' +
                                f'<div style="color:#8892b0;font-size:.82rem;">📅 {row3["Date"]} · {str(row3["Reason"])[:75]}</div></div>',
                                unsafe_allow_html=True)
                        with lc2:
                            if st.button("✅ Approve",key=f"lv_ok_{idx2}"):
                                ldf.loc[idx2,"Status"]="Approved"; ldf.to_csv(LEAVE_FILE,index=False); st.rerun()
                        with lc3:
                            if st.button("❌ Reject",key=f"lv_no_{idx2}"):
                                ldf.loc[idx2,"Status"]="Rejected"; ldf.to_csv(LEAVE_FILE,index=False); st.rerun()
                else:
                    st.success("✅ No pending leave requests.")
                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                st.markdown("**All Leave Requests:**")
                ldf_d=ldf.sort_values("Date",ascending=False).reset_index(drop=True); ldf_d.index+=1
                st.dataframe(ldf_d,use_container_width=True,hide_index=False)
        except Exception as e: st.info(f"No leave data. ({e})")

    # ── Logout ──
    with tlo:
        st.markdown(
            '<div class="hero" style="text-align:center;padding:3rem;">' +
            '<div style="font-size:5rem;">\U0001f6e1\ufe0f</div>' +
            '<h3 style="font-family:Syne;color:#f0f4ff;">Admin Sign Out</h3></div>',
            unsafe_allow_html=True)
        if st.button("🚪 Logout Admin",key="adm_lo"):
            st.session_state.admin_authenticated=False
            st.session_state.current_role=None
            st.session_state.page="landing"; st.rerun()


_page = st.session_state.page
_role = st.session_state.current_role

if _page == "landing":
    page_landing()

elif _page == "portal":
    if _role == "Student":
        if st.session_state.logged_in_user is None:
            student_login()
        else:
            student_dashboard()
    elif _role == "Teacher":
        if st.session_state.logged_in_teacher_subject is None:
            teacher_login()
        else:
            teacher_dashboard()
    elif _role == "Admin":
        if not st.session_state.admin_authenticated:
            admin_login()
        else:
            admin_dashboard()
    else:
        st.session_state.page = "landing"
        st.rerun()