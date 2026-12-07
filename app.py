
# Install requirements:
# pip install streamlit pillow

import streamlit as st
import sqlite3
import hashlib
import secrets
import os
import uuid
from datetime import datetime
from contextlib import contextmanager

# -------------------- CONFIGURATION --------------------

st.set_page_config(
    page_title="MedXray - Patient Management System",
    page_icon="🩻",
    layout="wide"
)

DB_NAME = "medxray.db"
UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -------------------- DATABASE --------------------

@contextmanager
def database():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    return salt + "$" + hashed


def verify_password(password, stored_password):
    try:
        salt, stored_hash = stored_password.split("$")
        return secrets.compare_digest(
            hash_password(password, salt).split("$")[1],
            stored_hash
        )
    except Exception:
        return False


def initialize_database():
    with database() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                technician_id INTEGER NOT NULL,
                xray_path TEXT NOT NULL,
                notes TEXT,
                status TEXT DEFAULT 'Pending',
                doctor_report TEXT DEFAULT '',
                doctor_id INTEGER,
                upload_date TEXT,
                review_date TEXT,
                FOREIGN KEY(patient_id) REFERENCES users(id),
                FOREIGN KEY(technician_id) REFERENCES users(id),
                FOREIGN KEY(doctor_id) REFERENCES users(id)
            )
        """)

        demo_users = [
            ("P101", "patient123", "Patient One", "patient"),
            ("P102", "patient123", "Patient Two", "patient"),
            ("DOC01", "doctor123", "Dr. Sharma", "doctor"),
            ("TECH01", "tech123", "Technician One", "technician")
        ]

        for username, password, name, role in demo_users:
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if not existing:
                conn.execute("""
                    INSERT INTO users (username, password, name, role)
                    VALUES (?, ?, ?, ?)
                """, (
                    username,
                    hash_password(password),
                    name,
                    role
                ))


initialize_database()

# -------------------- CUSTOM CSS --------------------

st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}

.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #12345a;
}

.subtitle {
    color: #64748b;
    font-size: 16px;
}

.dashboard-card {
    background: white;
    padding: 22px;
    border-radius: 15px;
    border: 1px solid #e2e8f0;
    margin-bottom: 15px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
}

.stButton button {
    border-radius: 8px;
    font-weight: 600;
}

hr {
    border-color: #dce4ef;
}
</style>
""", unsafe_allow_html=True)

# -------------------- SESSION STATE --------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "username" not in st.session_state:
    st.session_state.username = None

if "name" not in st.session_state:
    st.session_state.name = None

if "role" not in st.session_state:
    st.session_state.role = None


# -------------------- COMMON FUNCTIONS --------------------

def get_user_by_username(username):
    with database() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()


def get_patients():
    with database() as conn:
        return conn.execute("""
            SELECT id, username, name
            FROM users
            WHERE role = 'patient'
            ORDER BY name
        """).fetchall()


def logout():
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.name = None
    st.session_state.role = None
    st.rerun()


def page_header(title, subtitle):
    st.markdown(f"""
        <div class="main-title">{title}</div>
        <div class="subtitle">{subtitle}</div>
        <hr>
    """, unsafe_allow_html=True)


def show_case_details(case):
    st.markdown(f"**Case ID:** #{case['id']}")
    st.markdown(f"**Uploaded:** {case['upload_date']}")
    st.markdown(f"**Status:** {case['status']}")
    st.markdown(f"**Technician notes:** {case['notes'] or 'No notes'}")


# -------------------- LOGIN PAGE --------------------


def login_page():

    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #f8faff, #eef3fb);
    }

    .brand {
        font-size: 30px;
        font-weight: 800;
        color: #17365c;
    }

    .welcome {
        text-align: center;
        font-size: 38px;
        font-weight: 800;
        color: #17365c;
        margin-top: 55px;
    }

    .subtitle {
        text-align: center;
        color: #64748b;
        font-size: 17px;
        margin-bottom: 35px;
    }

    .role-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 25px 15px;
        text-align: center;
        min-height: 210px;
    }

    .role-icon {
        font-size: 55px;
        margin-bottom: 10px;
    }

    .role-name {
        color: #17365c;
        font-size: 22px;
        font-weight: 700;
    }

    .role-description {
        color: #64748b;
        font-size: 14px;
        min-height: 45px;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="brand">🩻 MedXray</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="welcome">Welcome to MedXray</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Choose your role to continue</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    roles = [
        {
            "column": col1,
            "icon": "👤",
            "name": "Patient",
            "description": "Access your X-ray records, medical reports and health information.",
            "role": "patient"
        },
        {
            "column": col2,
            "icon": "🩺",
            "name": "Doctor",
            "description": "Review X-ray images, examine cases and approve medical reports.",
            "role": "doctor"
        },
        {
            "column": col3,
            "icon": "🩻",
            "name": "Technician",
            "description": "Upload patient X-ray images and manage submitted cases.",
            "role": "technician"
        }
    ]

    for item in roles:
        with item["column"]:
            st.markdown(f"""
            <div class="role-card">
                <div class="role-icon">{item['icon']}</div>
                <div class="role-name">{item['name']}</div>
                <div class="role-description">
                    {item['description']}
                </div>
            </div>
            """, unsafe_allow_html=True)

            if st.button(
                f"Continue as {item['name']} ➜",
                key=f"select_{item['role']}",
                use_container_width=True
            ):
                st.session_state.selected_role = item["role"]
                st.rerun()

    # Login section after selecting a role
    if "selected_role" in st.session_state:

        selected_role = st.session_state.selected_role

        role_names = {
            "patient": "Patient",
            "doctor": "Doctor",
            "technician": "Technician"
        }

        st.divider()

        st.markdown(
            f"### Login as {role_names[selected_role]}"
        )

        username = st.text_input(
            "Username",
            key="login_username"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        login_col, back_col = st.columns(2)

        with login_col:
            if st.button("Login", use_container_width=True):

                user = get_user_by_username(username.strip())

                if (
                    user
                    and verify_password(password, user["password"])
                    and user["role"] == selected_role
                ):

                    st.session_state.logged_in = True
                    st.session_state.user_id = user["id"]
                    st.session_state.username = user["username"]
                    st.session_state.name = user["name"]
                    st.session_state.role = user["role"]

                    del st.session_state.selected_role
                    st.rerun()

                else:
                    st.error(
                        "Invalid credentials or incorrect role selected."
                    )

        with back_col:
            if st.button("Back", use_container_width=True):
                del st.session_state.selected_role
                st.rerun()

    st.markdown("---")
    st.caption(
        "MedXray | Smart Orthopaedic X-Ray Management System"
    )


# -------------------- PATIENT DASHBOARD --------------------

def patient_dashboard():

    page_header(
        "👤 Patient Dashboard",
        "View your X-ray records and approved medical reports."
    )

    user_id = st.session_state.user_id

    # IMPORTANT: Only fetch cases belonging to the logged-in patient.
    with database() as conn:
        cases = conn.execute("""
            SELECT cases.*, users.name AS technician_name
            FROM cases
            LEFT JOIN users ON cases.technician_id = users.id
            WHERE cases.patient_id = ?
            ORDER BY cases.id DESC
        """, (user_id,)).fetchall()

    total = len(cases)
    approved = sum(1 for c in cases if c["status"] == "Approved")
    pending = sum(1 for c in cases if c["status"] == "Pending")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total X-rays", total)
    c2.metric("Approved Reports", approved)
    c3.metric("Pending Reports", pending)

    st.divider()
    st.subheader("My X-ray Records")

    if not cases:
        st.info("You don't have any X-ray records yet.")
        return

    for case in cases:

        with st.container(border=True):

            left, right = st.columns([1.4, 1])

            with left:
                st.markdown(f"### X-ray Case #{case['id']}")
                show_case_details(case)

            with right:
                if case["status"] == "Approved":
                    st.success("Report Approved")
                elif case["status"] == "Rejected":
                    st.error("Report Rejected")
                else:
                    st.warning("Waiting for Doctor Review")

            if os.path.exists(case["xray_path"]):
                st.image(
                    case["xray_path"],
                    caption=f"X-ray Case #{case['id']}",
                    use_container_width=True
                )

            if case["status"] == "Approved":
                st.markdown("#### Doctor's Report")
                st.info(case["doctor_report"] or "No report entered.")

                st.caption(
                    f"Reviewed on: {case['review_date'] or 'Not available'}"
                )

            elif case["status"] == "Rejected":
                st.markdown("#### Doctor's Remarks")
                st.error(case["doctor_report"] or "No remarks entered.")

# -------------------- TECHNICIAN DASHBOARD --------------------

def technician_dashboard():

    page_header(
        "🩻 Technician Dashboard",
        "Upload patient X-rays and send cases for doctor review."
    )

    patients = get_patients()

    with database() as conn:
        my_cases = conn.execute("""
            SELECT *
            FROM cases
            WHERE technician_id = ?
            ORDER BY id DESC
        """, (st.session_state.user_id,)).fetchall()

    c1, c2 = st.columns(2)

    c1.metric("Cases Uploaded", len(my_cases))
    c2.metric(
        "Pending Cases",
        sum(1 for c in my_cases if c["status"] == "Pending")
    )

    st.divider()
    st.subheader("Upload New X-ray")

    if not patients:
        st.warning("No patient accounts are available.")
        return

    with st.container(border=True):

        patient_options = {
            f"{p['name']} ({p['username']})": p["id"]
            for p in patients
        }

        selected_patient = st.selectbox(
            "Select Patient",
            list(patient_options.keys())
        )

        uploaded_file = st.file_uploader(
            "Upload X-ray Image",
            type=["png", "jpg", "jpeg"],
            help="Upload an X-ray image in PNG or JPG format."
        )

        notes = st.text_area(
            "Technician Notes",
            placeholder="Enter relevant information about this X-ray..."
        )

        if uploaded_file:
            st.image(
                uploaded_file,
                caption="X-ray Preview",
                use_container_width=True
            )

        if st.button("Upload X-ray", use_container_width=True):

            if uploaded_file is None:
                st.error("Please select an X-ray image first.")

            else:
                extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
                unique_filename = f"{uuid.uuid4().hex}.{extension}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)

                with open(file_path, "wb") as file:
                    file.write(uploaded_file.getvalue())

                with database() as conn:
                    conn.execute("""
                        INSERT INTO cases (
                            patient_id,
                            technician_id,
                            xray_path,
                            notes,
                            status,
                            upload_date
                        )
                        VALUES (?, ?, ?, ?, 'Pending', ?)
                    """, (
                        patient_options[selected_patient],
                        st.session_state.user_id,
                        file_path,
                        notes,
                        datetime.now().strftime("%d-%m-%Y %I:%M %p")
                    ))

                st.success(
                    "X-ray uploaded successfully and sent to the doctor!"
                )
                st.rerun()

    st.divider()
    st.subheader("My Uploaded Cases")

    if not my_cases:
        st.info("You haven't uploaded any cases yet.")

    for case in my_cases:

        with st.container(border=True):
            st.markdown(f"### Case #{case['id']}")
            show_case_details(case)

            if os.path.exists(case["xray_path"]):
                st.image(
                    case["xray_path"],
                    use_container_width=True
                )

# -------------------- DOCTOR DASHBOARD --------------------

def doctor_dashboard():

    page_header(
        "🩺 Doctor Dashboard",
        "Review uploaded X-rays and approve or reject patient cases."
    )

    with database() as conn:
        cases = conn.execute("""
            SELECT
                cases.*,
                patients.name AS patient_name,
                patients.username AS patient_username,
                technicians.name AS technician_name
            FROM cases
            JOIN users AS patients
                ON cases.patient_id = patients.id
            JOIN users AS technicians
                ON cases.technician_id = technicians.id
            ORDER BY cases.id DESC
        """).fetchall()

    pending = [c for c in cases if c["status"] == "Pending"]
    approved = [c for c in cases if c["status"] == "Approved"]
    rejected = [c for c in cases if c["status"] == "Rejected"]

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Cases", len(cases))
    c2.metric("Pending Review", len(pending))
    c3.metric("Approved Cases", len(approved))

    st.divider()

    tab1, tab2 = st.tabs(["Pending Reviews", "All Cases"])

    with tab1:

        st.subheader("Cases Awaiting Review")

        if not pending:
            st.success("There are no pending cases.")

        for case in pending:

            with st.container(border=True):

                st.markdown(f"### X-ray Case #{case['id']}")

                st.markdown(
                    f"**Patient:** {case['patient_name']} "
                    f"({case['patient_username']})"
                )

                st.markdown(
                    f"**Technician:** {case['technician_name']}"
                )

                st.markdown(f"**Uploaded:** {case['upload_date']}")
                st.markdown(
                    f"**Technician Notes:** {case['notes'] or 'None'}"
                )

                if os.path.exists(case["xray_path"]):
                    st.image(
                        case["xray_path"],
                        caption="Uploaded X-ray",
                        use_container_width=True
                    )
                else:
                    st.error("X-ray image file not found.")

                st.markdown("#### Doctor's Report / Remarks")

                report = st.text_area(
                    "Enter findings or remarks",
                    key=f"report_{case['id']}",
                    placeholder="Enter your review of the X-ray..."
                )

                col1, col2 = st.columns(2)

                with col1:
                    if st.button(
                        "Approve Case",
                        key=f"approve_{case['id']}",
                        use_container_width=True
                    ):

                        if not report.strip():
                            st.error("Please enter the doctor's report.")
                        else:
                            with database() as conn:
                                conn.execute("""
                                    UPDATE cases
                                    SET status = 'Approved',
                                        doctor_report = ?,
                                        doctor_id = ?,
                                        review_date = ?
                                    WHERE id = ? AND status = 'Pending'
                                """, (
                                    report.strip(),
                                    st.session_state.user_id,
                                    datetime.now().strftime(
                                        "%d-%m-%Y %I:%M %p"
                                    ),
                                    case["id"]
                                ))

                            st.success("Case approved successfully!")
                            st.rerun()

                with col2:
                    if st.button(
                        "Reject Case",
                        key=f"reject_{case['id']}",
                        use_container_width=True
                    ):

                        if not report.strip():
                            st.error("Please enter the reason for rejection.")
                        else:
                            with database() as conn:
                                conn.execute("""
                                    UPDATE cases
                                    SET status = 'Rejected',
                                        doctor_report = ?,
                                        doctor_id = ?,
                                        review_date = ?
                                    WHERE id = ? AND status = 'Pending'
                                """, (
                                    report.strip(),
                                    st.session_state.user_id,
                                    datetime.now().strftime(
                                        "%d-%m-%Y %I:%M %p"
                                    ),
                                    case["id"]
                                ))

                            st.warning("Case rejected.")
                            st.rerun()

    with tab2:

        st.subheader("All Patient Cases")

        if not cases:
            st.info("No cases have been uploaded yet.")

        for case in cases:

            with st.container(border=True):

                st.markdown(f"### Case #{case['id']}")

                st.write(f"**Patient:** {case['patient_name']}")
                st.write(f"**Technician:** {case['technician_name']}")
                st.write(f"**Status:** {case['status']}")
                st.write(f"**Uploaded:** {case['upload_date']}")

                if os.path.exists(case["xray_path"]):
                    st.image(
                        case["xray_path"],
                        use_container_width=True
                    )

                if case["doctor_report"]:
                    st.write("**Doctor's Report:**")
                    st.info(case["doctor_report"])

# -------------------- MAIN APPLICATION --------------------

def main():

    if not st.session_state.logged_in:
        login_page()
        return

    role = st.session_state.role

    # Sidebar navigation
    with st.sidebar:

        st.markdown("# 🩻 MedXray")
        st.caption("Healthcare Management System")

        st.divider()

        if role == "patient":
            st.markdown("### 👤 Patient Portal")
        elif role == "doctor":
            st.markdown("### 🩺 Doctor Portal")
        elif role == "technician":
            st.markdown("### 🩻 Technician Portal")

        st.write(f"**Welcome, {st.session_state.name}**")
        st.caption(f"Username: {st.session_state.username}")

        st.divider()

        if st.button("Logout", use_container_width=True):
            logout()

    # Role-based dashboard access
    if role == "patient":
        patient_dashboard()

    elif role == "doctor":
        doctor_dashboard()

    elif role == "technician":
        technician_dashboard()

    else:
        st.error("Unauthorized role.")
        logout()


if __name__ == "__main__":
    main()
