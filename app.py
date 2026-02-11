"""
AI-Driven Smart Healthcare Appointment System
Patient Portal: Login / Register → Dashboard & Appointment Booking
"""

import streamlit as st
from datetime import date, timedelta
from database.connection import initialize_pool
from services.patient_service import (
    register_patient, get_patient_by_phone,
    verify_patient_login, patient_has_password
)
from services.symptom_service import save_symptom
from services.gemini_service import analyze_symptoms, get_urgency_label, get_urgency_color
from services.appointment_service import (
    save_prediction, find_available_doctor, create_appointment,
    get_all_specializations, get_patient_appointments,
    cancel_appointment, reschedule_appointment
)
from services.medical_service import (
    get_prescriptions_by_appointment, get_medical_record_by_appointment,
    submit_feedback, check_feedback_exists
)
from services.audit_service import log_action

# Page configuration
st.set_page_config(
    page_title="Patient Portal",
    page_icon="👤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database connection
@st.cache_resource
def init_database():
    """Initialize database connection pool (cached)"""
    initialize_pool()
    return True

init_database()

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #0066CC;
        text-align: center;
        padding: 1rem 0;
        border-bottom: 3px solid #0066CC;
        margin-bottom: 2rem;
    }
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1.5rem;
        background-color: #D4EDDA;
        border-left: 5px solid #28A745;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .urgency-high {
        background-color: #FFEBEE;
        border-left: 5px solid #F44336;
        padding: 1rem;
        border-radius: 5px;
    }
    .urgency-medium {
        background-color: #FFF3E0;
        border-left: 5px solid #FF9800;
        padding: 1rem;
        border-radius: 5px;
    }
    .urgency-low {
        background-color: #E8F5E9;
        border-left: 5px solid #4CAF50;
        padding: 1rem;
        border-radius: 5px;
    }
    .info-box {
        padding: 1rem;
        background-color: #E3F2FD;
        border-left: 5px solid #2196F3;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .login-header {
        font-size: 2rem; font-weight: 800;
        background: linear-gradient(135deg, #0D47A1, #1976D2, #42A5F5);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        text-align: center; padding: 0.8rem 0;
    }
    .header-line {
        height: 4px;
        background: linear-gradient(90deg, transparent, #1976D2, #42A5F5, #1976D2, transparent);
        border: none; border-radius: 2px; margin-bottom: 1.5rem;
    }
    .stat-row { display: flex; gap: 1rem; margin-bottom: 1.5rem; }
    .stat-box { flex:1; padding:1.1rem 0.8rem; border-radius:12px;
                text-align:center; color:#fff; box-shadow:0 3px 10px rgba(0,0,0,0.13); }
    .stat-box .stat-num  { font-size:2rem; font-weight:800; }
    .stat-box .stat-label{ font-size:0.85rem; opacity:0.9; }
    .sb-total   { background: linear-gradient(135deg,#00695C,#4DB6AC); }
    .sb-active  { background: linear-gradient(135deg,#1565C0,#42A5F5); }
    .sb-done    { background: linear-gradient(135deg,#2E7D32,#66BB6A); }
    .sb-cancel  { background: linear-gradient(135deg,#C62828,#EF5350); }
    .apt-card { border:1px solid #ddd; border-radius:12px; padding:1.2rem;
                margin:0.6rem 0; background:#fff; }
    .ac-confirmed { border-left:6px solid #1976D2; }
    .ac-completed { border-left:6px solid #4CAF50; }
    .ac-cancelled { border-left:6px solid #9E9E9E; }
    .ac-pending   { border-left:6px solid #FF9800; }
    </style>
""", unsafe_allow_html=True)

# ── Session State ──
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "patient_info" not in st.session_state:
    st.session_state.patient_info = None


def do_logout():
    st.session_state.logged_in = False
    st.session_state.patient_info = None


# ╔═══════════════════════════════════════════════╗
# ║  LOGIN / REGISTER PAGE  (shown when not       ║
# ║  logged in)                                    ║
# ╚═══════════════════════════════════════════════╝
if not st.session_state.logged_in:

    # Header
    st.markdown('<div class="main-header">👤 Patient Portal</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Login or Register to book appointments & manage your health</div>', unsafe_allow_html=True)

    # Sidebar (minimal for non-logged-in users)
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/hospital.png", width=80)
        st.markdown("### 📋 How It Works")
        st.markdown("""
        1. **Register** as a new patient
        2. **Login** with phone & password
        3. **Describe** your symptoms
        4. **AI analyzes** urgency level
        5. **Auto-assign** doctor by priority
        """)
        st.divider()
        st.markdown("### 🔗 Quick Links")
        st.page_link("pages/1_Appointments.py", label="📊 Appointment Queue", icon="📊")
        st.page_link("pages/2_Doctor_Portal.py", label="👨‍⚕️ Doctor Portal", icon="👨‍⚕️")
        st.page_link("pages/4_Analytics.py", label="📊 Analytics", icon="📊")
        st.page_link("pages/5_Audit_Log.py", label="📝 Audit Log", icon="📝")
        st.page_link("pages/6_Redis_Store.py", label="🗄️ Redis Store", icon="🗄️")

    # ── Centered Login / Register tabs ──
    _left, center, _right = st.columns([0.8, 2, 0.8])

    with center:
        tab_login, tab_register = st.tabs(["🔑 Login", "📝 Register (New Patient)"])

        # ── LOGIN TAB ──
        with tab_login:
            st.markdown("#### Sign in with your phone number & password")
            with st.form("login_form"):
                login_phone = st.text_input("Phone Number", placeholder="Enter your registered 10-digit number", max_chars=15)
                login_password = st.text_input("Password", type="password", placeholder="Enter your password")
                login_btn = st.form_submit_button("🔑 Login", use_container_width=True, type="primary")

            if login_btn:
                if not login_phone or not login_password:
                    st.error("Please fill in both fields.")
                elif not login_phone.isdigit() or len(login_phone) < 10:
                    st.error("Please enter a valid 10-digit phone number.")
                else:
                    patient = verify_patient_login(login_phone, login_password)
                    if patient:
                        st.session_state.logged_in = True
                        st.session_state.patient_info = patient
                        log_action('LOGIN', 'patients', patient['patient_id'],
                                   patient['full_name'],
                                   description='Patient logged in via home page')
                        st.rerun()
                    else:
                        st.error("❌ Invalid phone number or password. Please try again or register first.")

        # ── REGISTER TAB ──
        with tab_register:
            st.markdown("#### Create a new patient account")
            with st.form("register_form"):
                col1, col2 = st.columns(2)
                with col1:
                    reg_first = st.text_input("First Name *", placeholder="Enter first name")
                    reg_last = st.text_input("Last Name", placeholder="Enter last name (optional)")
                    reg_age = st.number_input("Age *", min_value=1, max_value=120, value=25)
                with col2:
                    reg_gender = st.selectbox("Gender *", ["Male", "Female", "Other"])
                    reg_phone = st.text_input("Phone Number *", placeholder="10-digit number", max_chars=15)
                    reg_allergies = st.text_area("Known Allergies", placeholder="None", height=80)

                st.divider()
                reg_pwd = st.text_input("Create Password *", type="password", placeholder="Minimum 4 characters")
                reg_confirm = st.text_input("Confirm Password *", type="password", placeholder="Re-enter password")

                reg_btn = st.form_submit_button("📝 Register & Create Account", use_container_width=True, type="primary")

            if reg_btn:
                # Validation
                if not reg_first or not reg_phone or not reg_pwd:
                    st.error("❌ Please fill all required fields (marked with *).")
                elif not reg_phone.isdigit() or len(reg_phone) < 10:
                    st.error("❌ Please enter a valid 10-digit phone number.")
                elif len(reg_pwd) < 4:
                    st.error("❌ Password must be at least 4 characters.")
                elif reg_pwd != reg_confirm:
                    st.error("❌ Passwords do not match.")
                else:
                    # Check if phone already registered
                    existing = get_patient_by_phone(reg_phone)
                    if existing:
                        if patient_has_password(reg_phone):
                            st.error("❌ This phone number is already registered. Please login instead.")
                        else:
                            st.warning("⚠️ A patient record exists for this phone but no password is set. "
                                       "Please contact the hospital to reset your account.")
                    else:
                        patient_id = register_patient(
                            first_name=reg_first,
                            last_name=reg_last or "",
                            gender=reg_gender,
                            age=reg_age,
                            phone=reg_phone,
                            password=reg_pwd,
                            allergies=reg_allergies or "None"
                        )
                        if patient_id:
                            log_action('INSERT', 'patients', patient_id, 'system',
                                       new_values=f'name={reg_first} {reg_last}, phone={reg_phone}',
                                       description=f'New patient registered: {reg_first} {reg_last}')
                            st.success("✅ Registration successful! You can now login with your phone number and password.")
                            st.balloons()
                        else:
                            st.error("❌ Registration failed. Please try again.")

    st.stop()  # ← nothing below renders until logged in


# ╔═══════════════════════════════════════════════╗
# ║  LOGGED-IN AREA  — Dashboard + Booking         ║
# ╚═══════════════════════════════════════════════╝
patient = st.session_state.patient_info

# Header
st.markdown('<div class="main-header">👤 Patient Portal</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Book appointments, view history & manage your health</div>', unsafe_allow_html=True)

# Sidebar (logged-in view)
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/hospital.png", width=80)
    st.markdown(f"### 👤 {patient['full_name']}")
    st.markdown(f"📱 {patient['phone']}")
    st.markdown(f"🎂 Age: {patient['age']} | {patient['gender']}")
    if patient.get('allergies') and patient['allergies'] != 'None':
        st.markdown(f"⚠️ Allergies: {patient['allergies']}")
    st.divider()
    if st.button("🚪 Logout", use_container_width=True):
        do_logout()
        st.rerun()
    st.divider()
    st.markdown("### 🎯 Features")
    st.markdown("""
    - ✅ AI-powered diagnosis
    - ✅ Urgency-based scheduling
    - ✅ Smart doctor assignment
    - ✅ Real-time queue updates
    - ✅ Post-consultation records
    - ✅ Analytics dashboard
    - ✅ Audit trail (triggers)
    """)
    st.divider()
    st.markdown("### 🔗 Quick Links")
    st.page_link("pages/1_Appointments.py", label="📊 Appointment Queue", icon="📊")
    st.page_link("pages/2_Doctor_Portal.py", label="👨‍⚕️ Doctor Portal", icon="👨‍⚕️")
    st.page_link("pages/4_Analytics.py", label="📊 Analytics", icon="📊")
    st.page_link("pages/5_Audit_Log.py", label="📝 Audit Log", icon="📝")
    st.page_link("pages/6_Redis_Store.py", label="🗄️ Redis Store", icon="🗄️")

# Welcome banner
st.markdown(f"""
<div style="padding:1.2rem 2rem; background:linear-gradient(135deg,#0D47A1 0%,#1565C0 40%,#1E88E5 100%);
     border-radius:14px; margin-bottom:1.5rem; color:#fff; box-shadow:0 4px 15px rgba(13,71,161,0.35);">
    <h3 style="margin:0 0 0.3rem; color:#fff;">👋 Welcome, {patient['full_name']}!</h3>
    <p style="margin:0; color:#BBDEFB;">📱 <strong>{patient['phone']}</strong> &bull;
       🎂 <strong>{patient['age']} yrs</strong> &bull; {patient['gender']}</p>
</div>
""", unsafe_allow_html=True)

# ── Appointment statistics ──
appointments = get_patient_appointments(patient['patient_id'])
total = len(appointments)
active = sum(1 for a in appointments if a['status'] in ('Confirmed', 'Pending'))
completed = sum(1 for a in appointments if a['status'] == 'Completed')
cancelled = sum(1 for a in appointments if a['status'] == 'Cancelled')

st.markdown(f"""
<div class="stat-row">
    <div class="stat-box sb-total"><div class="stat-num">{total}</div><div class="stat-label">Total</div></div>
    <div class="stat-box sb-active"><div class="stat-num">{active}</div><div class="stat-label">Active</div></div>
    <div class="stat-box sb-done"><div class="stat-num">{completed}</div><div class="stat-label">Completed</div></div>
    <div class="stat-box sb-cancel"><div class="stat-num">{cancelled}</div><div class="stat-label">Cancelled</div></div>
</div>
""", unsafe_allow_html=True)

st.divider()

# ──────────────────────────────────────────────────
#   MAIN TABS: Book Appointment | Upcoming | History
# ──────────────────────────────────────────────────
tab_book, tab_upcoming, tab_history = st.tabs([
    "🩺 Book New Appointment", "📅 Upcoming / Active", "📜 History"
])

# ── helpers for appointment cards ──
def _status_class(status):
    return {"Confirmed": "ac-confirmed", "Pending": "ac-pending",
            "Completed": "ac-completed", "Cancelled": "ac-cancelled"}.get(status, "")

def _status_icon(status):
    return {"Confirmed": "🔵", "Pending": "🟠",
            "Completed": "✅", "Cancelled": "⛔"}.get(status, "")

# ╭────────────────────────────────────────╮
# │  TAB 1 — Book New Appointment           │
# ╰────────────────────────────────────────╯
with tab_book:
    st.markdown("## 🩺 Symptom Submission & Appointment Booking")

    with st.form("symptom_form", clear_on_submit=True):
        st.markdown("#### Describe Your Symptoms")
        st.info("💡 Provide detailed symptoms for accurate AI analysis (minimum 50 characters)")

        symptom_text = st.text_area(
            "Describe your symptoms in detail *",
            placeholder="Example: I have been experiencing severe chest pain for the last 2 hours. "
                        "The pain is radiating to my left arm and I'm feeling nauseous. "
                        "I'm also sweating excessively...",
            height=150,
            help="Include: What you're feeling, how long, severity, any related symptoms"
        )

        char_count = len(symptom_text.strip())
        if char_count < 50:
            st.warning(f"⚠️ Please provide more details ({char_count}/50 characters)")
        else:
            st.success(f"✅ Sufficient detail provided ({char_count} characters)")

        st.divider()

        col3, col4 = st.columns(2)

        with col3:
            st.markdown("#### Appointment Preferences")
            specializations = get_all_specializations()
            preferred_spec = st.selectbox(
                "Preferred Specialization",
                ["General Medicine"] + specializations,
                help="AI may suggest different specialization based on symptoms"
            )

        with col4:
            st.markdown("#### Schedule")
            min_date = date.today()
            max_date = date.today() + timedelta(days=7)
            appointment_date = st.date_input(
                "Preferred Date",
                value=date.today(),
                min_value=min_date,
                max_value=max_date
            )
            consultation_mode = st.radio("Consultation Mode", ["Offline", "Online"], horizontal=True)

        st.markdown("")
        submitted = st.form_submit_button(
            "🔍 Analyze Symptoms & Book Appointment",
            use_container_width=True, type="primary"
        )

    # Process form submission
    if submitted:
        if not symptom_text.strip():
            st.error("❌ Please describe your symptoms.")
        elif char_count < 50:
            st.error("❌ Symptom description too short. Please provide at least 50 characters.")
        else:
            progress_bar = st.progress(0)
            status_text = st.empty()

            try:
                patient_id = patient['patient_id']

                status_text.text("Step 1/4: Recording symptoms...")
                progress_bar.progress(25)
                symptom_id = save_symptom(patient_id, symptom_text.strip())
                if not symptom_id:
                    st.error("❌ Failed to save symptoms")
                    st.stop()

                status_text.text("Step 2/4: Analyzing symptoms with AI... (may take 10-15 seconds)")
                progress_bar.progress(50)
                diagnosis = analyze_symptoms(symptom_text)
                if not diagnosis:
                    st.error("❌ AI analysis failed")
                    st.stop()

                status_text.text("Step 3/4: Saving diagnostic results...")
                progress_bar.progress(75)
                prediction_id = save_prediction(symptom_id, diagnosis)

                status_text.text("Step 4/4: Scheduling appointment...")
                progress_bar.progress(90)

                doctor = find_available_doctor(preferred_spec, appointment_date)
                if not doctor:
                    st.warning(f"⚠️ No {preferred_spec} available on {appointment_date}. Trying General Medicine...")
                    doctor = find_available_doctor("General Medicine", appointment_date)
                if not doctor:
                    st.error("❌ No doctors available on selected date. Please try another date.")
                    st.stop()

                appointment_id = create_appointment(
                    patient_id=patient_id,
                    doctor_id=doctor['doctor_id'],
                    symptom_id=symptom_id,
                    urgency_level=diagnosis['urgency_level'],
                    appointment_date=appointment_date,
                    mode=consultation_mode
                )

                log_action('INSERT', 'appointments', appointment_id, 'system',
                           new_values=f'patient_id={patient_id}, doctor={doctor["name"]}, urgency={diagnosis["urgency_level"]}',
                           description=f'Appointment APT-{appointment_id:03d} booked')

                progress_bar.progress(100)
                status_text.text("✅ Complete!")

                st.balloons()
                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                st.markdown("### ✅ Appointment Booked Successfully!")
                st.markdown(f"**Appointment ID:** APT-{appointment_id:03d}")
                st.markdown('</div>', unsafe_allow_html=True)

                # AI analysis results
                st.markdown("---")
                st.markdown("## 🤖 AI Diagnostic Analysis")

                urgency_level = diagnosis['urgency_level']
                urgency_label = get_urgency_label(urgency_level)
                urgency_emoji = get_urgency_color(urgency_level)

                if urgency_level >= 8:
                    urgency_class = "urgency-high"
                elif urgency_level >= 4:
                    urgency_class = "urgency-medium"
                else:
                    urgency_class = "urgency-low"

                st.markdown(f'<div class="{urgency_class}">', unsafe_allow_html=True)
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown("### 🔍 Primary Diagnosis")
                    st.markdown(f"**Condition:** {diagnosis['predicted_disease']}")
                    st.markdown(f"**Confidence:** {diagnosis['probability']}%")
                    if diagnosis.get('secondary_conditions'):
                        st.markdown("**Alternative Possibilities:**")
                        for cond in diagnosis['secondary_conditions'][:2]:
                            st.markdown(f"- {cond['disease']} ({cond['probability']}%)")
                with col_b:
                    st.markdown(f"### {urgency_emoji} Urgency Assessment")
                    st.markdown(f"**Level:** {urgency_level}/10 - **{urgency_label} PRIORITY**")
                    st.markdown(f"**Reason:** {diagnosis.get('urgency_reason', 'Based on symptom analysis')}")
                st.markdown('</div>', unsafe_allow_html=True)

                st.markdown("---")
                st.markdown("## 📋 Appointment Details")
                col_c, col_d = st.columns(2)
                with col_c:
                    st.markdown(f"""
                    **👨‍⚕️ Assigned Doctor:** Dr. {doctor['name']}  
                    **🏥 Specialization:** {preferred_spec}  
                    **🎓 Qualification:** {doctor['qualification']}  
                    """)
                with col_d:
                    st.markdown(f"""
                    **📅 Date:** {appointment_date.strftime('%B %d, %Y')}  
                    **🕐 Time:** Will be assigned based on urgency  
                    **💻 Mode:** {consultation_mode}  
                    """)

                st.markdown("---")
                st.info("ℹ️ **Disclaimer:** AI analysis is preliminary. Final diagnosis will be provided by the doctor during consultation.")

            except Exception as e:
                st.error(f"❌ An error occurred: {e}")
                st.exception(e)


# ╭────────────────────────────────────────╮
# │  TAB 2 — Upcoming / Active              │
# ╰────────────────────────────────────────╯
with tab_upcoming:
    upcoming = [a for a in appointments if a['status'] in ('Confirmed', 'Pending')]
    if not upcoming:
        st.info("No upcoming appointments. Use the **Book New Appointment** tab to schedule one!")
    for apt in upcoming:
        aid = apt['appointment_id']
        with st.container():
            st.markdown(f'<div class="apt-card {_status_class(apt["status"])}">', unsafe_allow_html=True)
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### {apt['appointment_code']}")
                st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']} ({apt['specialization']})")
                st.markdown(f"**📅** {apt['appointment_date']} at **🕐** {apt['appointment_time']}  |  **Mode:** {apt['mode']}")
            with c2:
                st.markdown(f"### {_status_icon(apt['status'])} {apt['status']}")
                st.markdown(f"**Urgency:** {apt['urgency_level']}/10")

            with st.expander("🩺 Details"):
                st.markdown(f"**Symptoms:** {apt['symptom_text']}")
                st.markdown(f"**🤖 AI Diagnosis:** {apt['predicted_disease']} ({apt['probability']}%)")
                st.markdown(f"**Reason:** {apt['urgency_reason']}")

            ac1, ac2 = st.columns(2)
            with ac1:
                if st.button("❌ Cancel Appointment", key=f"cancel_{aid}", use_container_width=True):
                    cancel_appointment(aid)
                    log_action('UPDATE', 'appointments', aid, patient['full_name'],
                               f'status={apt["status"]}', 'status=Cancelled',
                               f'Patient cancelled {apt["appointment_code"]}')
                    st.rerun()
            with ac2:
                default_date = max(apt['appointment_date'], date.today())
                new_date = st.date_input("Reschedule to", value=default_date,
                                         min_value=date.today(),
                                         max_value=date.today() + timedelta(days=14),
                                         key=f"resched_{aid}")
                if new_date != apt['appointment_date']:
                    if st.button("📅 Confirm Reschedule", key=f"rconf_{aid}", use_container_width=True):
                        reschedule_appointment(aid, new_date)
                        log_action('UPDATE', 'appointments', aid, patient['full_name'],
                                   f'date={apt["appointment_date"]}', f'date={new_date}',
                                   f'Patient rescheduled {apt["appointment_code"]}')
                        st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)


# ╭────────────────────────────────────────╮
# │  TAB 3 — History                        │
# ╰────────────────────────────────────────╯
with tab_history:
    past = [a for a in appointments if a['status'] in ('Completed', 'Cancelled')]
    if not past:
        st.info("No past appointments yet.")
    for apt in past:
        aid = apt['appointment_id']
        with st.container():
            st.markdown(f'<div class="apt-card {_status_class(apt["status"])}">', unsafe_allow_html=True)
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"### {apt['appointment_code']}")
                st.markdown(f"**👨‍⚕️** {apt['doctor_name']} ({apt['specialization']})  |  **📅** {apt['appointment_date']}")
                st.markdown(f"**🤖 Diagnosis:** {apt['predicted_disease']}")
            with c2:
                st.markdown(f"### {_status_icon(apt['status'])} {apt['status']}")

            if apt['status'] == 'Completed':
                record = get_medical_record_by_appointment(aid)
                if record:
                    with st.expander("📋 Medical Record & Prescriptions"):
                        st.success(f"**Final Diagnosis:** {record['diagnosis']}")
                        if record.get('notes'):
                            st.info(f"**Doctor Notes:** {record['notes']}")
                        rxs = get_prescriptions_by_appointment(aid)
                        if rxs:
                            st.markdown("**💊 Prescriptions:**")
                            for rx in rxs:
                                st.markdown(f"- **{rx['medicine_name']}** — {rx['dosage']} — {rx['duration']}")

                has_fb = check_feedback_exists(patient['patient_id'], aid)
                if has_fb:
                    st.caption("✅ You have already submitted feedback for this appointment.")
                else:
                    with st.expander("⭐ Give Feedback"):
                        with st.form(key=f"fb_{aid}"):
                            rating = st.slider("Rating", 1, 5, 4, key=f"rate_{aid}")
                            comment = st.text_area("Comment (optional)", key=f"comm_{aid}")
                            fb_btn = st.form_submit_button("Submit Feedback", use_container_width=True)
                        if fb_btn:
                            submit_feedback(patient['patient_id'], aid, rating, comment)
                            st.success("✅ Thank you for your feedback!")
                            st.rerun()

            st.markdown('</div>', unsafe_allow_html=True)


# Footer
st.markdown("---")
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    st.metric("📊 Database Tables", "11")
with col_f2:
    st.metric("🔗 Foreign Keys", "8+")
with col_f3:
    st.metric("🤖 AI Model", "Gemini 2.5")

st.markdown("""
<div style='text-align: center; color: #666; padding: 2rem 0;'>
    <p>Powered by MySQL + Streamlit + Google Gemini AI</p>
    <p style='font-size: 0.9rem;'>DBMS Mini Project - Healthcare Appointment System</p>
</div>
""", unsafe_allow_html=True)
