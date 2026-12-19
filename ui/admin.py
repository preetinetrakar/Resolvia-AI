import streamlit as st
import pandas as pd
import requests

from app.agents.admin_refund_service import get_refund_requests
from app.database.db import SessionLocal
from app.database.models import Refund, AuditLog


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Resolvia AI | Admin",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE_URL = "http://127.0.0.1:8000"


# ---------------- ADMIN AUTHENTICATION ----------------

if "admin_token" not in st.session_state:
    st.session_state.admin_token = None

if "admin_email" not in st.session_state:
    st.session_state.admin_email = None


if not st.session_state.admin_token:

    st.markdown("""
        <div style="text-align:center; padding:40px 10px;">
            <h1 style="color:#8B5CF6;">✦ RESOLVIA AI</h1>
            <h3 style="color:white;">Admin Portal</h3>
            <p style="color:#9CA3AF;">
                Secure access to refund management
            </p>
        </div>
    """, unsafe_allow_html=True)

    with st.form("admin_login_form"):

        email = st.text_input("Admin Email")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_clicked = st.form_submit_button(
            "Sign In",
            use_container_width=True
        )

        if login_clicked:

            if not email or not password:
                st.error("Enter both email and password.")

            else:
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/login",
                        data={
                            "username": email,
                            "password": password
                        },
                        timeout=15
                    )

                    if response.status_code == 200:

                        data = response.json()
                        user = data.get("user", data)

                        if user.get("role") != "admin":
                            st.error("Admin access only.")

                        elif not data.get("access_token"):
                            st.error("Login response did not contain an access token.")

                        else:
                            st.session_state.admin_token = data["access_token"]
                            st.session_state.admin_email = user.get("email", email)
                            st.rerun()

                    elif response.status_code in (400, 401):
                        st.error("Invalid email or password.")

                    else:
                        st.error(
                            f"Login failed: {response.status_code} - {response.text}"
                        )

                except requests.RequestException as error:
                    st.error(f"Cannot connect to API: {error}")

    st.stop()


# ---------------- SECURE API HELPER ----------------

def secure_refund_decision(refund_id, decision):

    token = st.session_state.get("admin_token")

    if not token:
        return {
            "success": False,
            "message": "Session expired. Please log in again."
        }

    try:
        response = requests.post(
            f"{API_BASE_URL}/refunds/decision",
            json={
                "refund_id": refund_id,
                "decision": decision
            },
            headers={
                "Authorization": f"Bearer {token}"
            },
            timeout=15
        )

        if response.status_code == 200:
            result = response.json()

            # The API may return the result directly.
            return result if isinstance(result, dict) else {
                "success": True,
                "message": "Decision completed."
            }

        if response.status_code == 401:
            st.session_state.admin_token = None
            st.session_state.admin_email = None
            return {
                "success": False,
                "message": "Session expired. Please log in again."
            }

        if response.status_code == 403:
            return {
                "success": False,
                "message": "You are not authorized to perform this action."
            }

        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        return {
            "success": False,
            "message": str(detail)
        }

    except requests.RequestException as error:
        return {
            "success": False,
            "message": f"API connection error: {error}"
        }


# ---------------- SIDEBAR AUTH STATUS ----------------

st.sidebar.success(
    f"Logged in: {st.session_state.admin_email}"
)

if st.sidebar.button("Logout", use_container_width=True):
    st.session_state.admin_token = None
    st.session_state.admin_email = None
    st.rerun()


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 80% 0%, #20204a 0%, transparent 35%),
        #0b1020;
    color: #f1f5f9;
}

section[data-testid="stSidebar"] {
    background: #10172a;
    border-right: 1px solid #27314c;
}

.hero {
    padding: 28px;
    border: 1px solid #37345f;
    border-radius: 20px;
    background: linear-gradient(120deg, #211d49, #14263b);
    margin-bottom: 24px;
}

.hero h1 {
    font-size: 34px;
    font-weight: 800;
    margin-bottom: 5px;
    color: white;
}

.hero p {
    color: #b7c5df;
    margin-bottom: 0;
}

.metric-card {
    background: linear-gradient(145deg, #171f35, #121a2d);
    border: 1px solid #293653;
    border-radius: 16px;
    padding: 22px;
    min-height: 125px;
}

.metric-label {
    color: #9eacc7;
    font-size: 13px;
}

.metric-value {
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
    margin-top: 10px;
}

.status-pending {
    color: #fbbf24;
    font-weight: 700;
}

.status-issued {
    color: #34d399;
    font-weight: 700;
}

.status-rejected {
    color: #fb7185;
    font-weight: 700;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 42px;
}

div[data-testid="stMetric"] {
    background: #151e32;
    border: 1px solid #303c59;
    padding: 18px;
    border-radius: 15px;
}

h1, h2, h3 {
    color: #f8fafc;
}

hr {
    border-color: #293653;
}
</style>
""", unsafe_allow_html=True)


# ---------------- DATA FUNCTIONS ----------------

def get_refund_counts():

    db = SessionLocal()

    try:
        return {
            "total": db.query(Refund).count(),

            "pending": db.query(Refund).filter(
                Refund.status == "pending_approval"
            ).count(),

            "approved": db.query(Refund).filter(
                Refund.status == "issued"
            ).count(),

            "rejected": db.query(Refund).filter(
                Refund.status == "rejected"
            ).count()
        }

    finally:
        db.close()


def get_audit_logs():

    db = SessionLocal()

    try:
        logs = (
            db.query(AuditLog)
            .order_by(AuditLog.timestamp.desc())
            .limit(50)
            .all()
        )

        return [
            {
                "Log ID": log.log_id,
                "Order ID": log.order_id,
                "Action": log.action,
                "Details": log.details,
                "Timestamp": str(log.timestamp)
            }
            for log in logs
        ]

    finally:
        db.close()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.markdown("## ✦ RESOLVIA AI")
    st.caption("INTELLIGENT SUPPORT PLATFORM")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Overview",
            "Refund Management",
            "Audit Logs",
            "Agent Activity"
        ]
    )

    st.divider()

    st.markdown("### SYSTEM STATUS")
    st.success("Database Connected")
    st.success("Gemini Agent Ready")
    st.success("MCP Service Configured")

    st.caption("Resolvia AI • Admin Console")


# ---------------- HEADER ----------------

st.markdown("""
<div class="hero">
    <h1>✦ Resolvia AI</h1>
    <p>Intelligent support. Autonomous resolution. Human-controlled decisions.</p>
</div>
""", unsafe_allow_html=True)


# ---------------- OVERVIEW ----------------

if page == "Overview":

    st.subheader("Platform Overview")
    st.caption("Monitor refund operations and platform activity.")

    counts = get_refund_counts()

    columns = st.columns(4)

    metrics = [
        ("TOTAL REFUNDS", counts["total"]),
        ("PENDING", counts["pending"]),
        ("APPROVED", counts["approved"]),
        ("REJECTED", counts["rejected"])
    ]

    for column, (label, value) in zip(columns, metrics):

        with column:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")
    st.subheader("Recent Pending Requests")

    pending = get_refund_requests()

    if pending:

        df = pd.DataFrame(pending)

        st.dataframe(
            df[
                [
                    "refund_id",
                    "order_id",
                    "customer_name",
                    "product",
                    "refund_amount",
                    "refund_status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No pending refund requests.")


# ---------------- REFUND MANAGEMENT ----------------

elif page == "Refund Management":

    st.subheader("Refund Management")

    st.caption(
        "Review customer refund requests and make administrator decisions."
    )

    selected_status = st.selectbox(
        "Filter by status",
        [
            "pending_approval",
            "issued",
            "rejected"
        ]
    )

    refunds = get_refund_requests(status=selected_status)

    if not refunds:
        st.info("No refund requests found for this status.")

    for refund in refunds:

        with st.container(border=True):

            left, right = st.columns([3, 1])

            with left:

                st.markdown(
                    f"### Refund #{refund['refund_id']}"
                )

                st.write(f"**Customer:** {refund['customer_name']}")
                st.write(f"**Email:** {refund['customer_email']}")
                st.write(f"**Product:** {refund['product']}")
                st.write(f"**Order ID:** {refund['order_id']}")

                st.write(
                    f"**Order amount:** ₹{refund['order_amount']:,.2f}"
                )

                st.write(
                    f"**Refund amount:** ₹{refund['refund_amount']:,.2f}"
                )

                st.caption(f"Requested: {refund['created_at']}")

                st.write(
                    f"Status: **{refund['refund_status']}**"
                )

            with right:

                if selected_status == "pending_approval":

                    if st.button(
                        "✓ Approve",
                        key=f"approve_{refund['refund_id']}",
                        use_container_width=True
                    ):

                        result = secure_refund_decision(
                            refund["refund_id"],
                            "approve"
                        )

                        if result.get("success"):
                            st.success(
                                result.get(
                                    "message",
                                    "Refund approved successfully."
                                )
                            )
                            st.rerun()

                        else:
                            st.error(
                                result.get(
                                    "message",
                                    "Refund approval failed."
                                )
                            )

                    if st.button(
                        "✕ Reject",
                        key=f"reject_{refund['refund_id']}",
                        use_container_width=True
                    ):

                        result = secure_refund_decision(
                            refund["refund_id"],
                            "reject"
                        )

                        if result.get("success"):
                            st.success(
                                result.get(
                                    "message",
                                    "Refund rejected successfully."
                                )
                            )
                            st.rerun()

                        else:
                            st.error(
                                result.get(
                                    "message",
                                    "Refund rejection failed."
                                )
                            )


# ---------------- AUDIT LOGS ----------------

elif page == "Audit Logs":

    st.subheader("Audit Logs")

    st.caption(
        "Track administrative decisions and recorded system actions."
    )

    logs = get_audit_logs()

    if logs:

        st.dataframe(
            pd.DataFrame(logs),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No audit logs available.")


# ---------------- AGENT ACTIVITY ----------------

elif page == "Agent Activity":

    st.subheader("Agent Activity")

    st.caption(
        "Overview of the Resolvia AI agent architecture."
    )

    agents = [
        (
            "Supervisor Agent",
            "Classifies incoming customer requests."
        ),
        (
            "Customer Support Agent",
            "Generates customer support responses using Gemini."
        ),
        (
            "Policy Agent",
            "Retrieves refund policy information using RAG."
        ),
        (
            "Refund Agent",
            "Processes eligible refund requests."
        ),
        (
            "MCP Tool Layer",
            "Connects the AI agent with backend tools."
        ),
        (
            "Admin Approval Layer",
            "Keeps final refund decisions under human control."
        )
    ]

    for name, description in agents:

        with st.container(border=True):
            st.markdown(f"### ✦ {name}")
            st.write(description)


# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "RESOLVIA AI • Agentic Customer Support & Refund Management"
)