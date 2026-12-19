
import os
import requests
import streamlit as st


st.set_page_config(
    page_title="Resolvia AI | Customer Support",
    page_icon="✦",
    layout="wide"
)

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# ---------------- SESSION STATE ----------------

defaults = {
    "customer_token": None,
    "customer_email": None,
    "customer_id": None,
    "messages": [],
    "orders": [],
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def api_request(method, endpoint, **kwargs):
    headers = kwargs.pop("headers", {})
    headers["Authorization"] = (
        f"Bearer {st.session_state.customer_token}"
    )

    return requests.request(
        method,
        f"{API_BASE_URL}{endpoint}",
        headers=headers,
        timeout=90,
        **kwargs
    )


def logout():
    for key in defaults:
        st.session_state[key] = defaults[key]
    st.rerun()


def handle_response_error(response):
    if response.status_code == 401:
        st.error("Your session has expired. Please log in again.")
        logout()

    elif response.status_code == 403:
        st.error("You are not authorized to access this resource.")

    else:
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text

        st.error(f"Request failed ({response.status_code}): {detail}")


# ---------------- LOGIN ----------------

if not st.session_state.customer_token:

    st.markdown("""
    <div style="text-align:center;padding:40px 10px;">
        <h1 style="color:#8B5CF6;">✦ RESOLVIA AI</h1>
        <h3>Customer Portal</h3>
        <p>Sign in to access intelligent customer support.</p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("customer_login_form"):

        email = st.text_input("Customer Email")
        password = st.text_input("Password", type="password")

        submitted = st.form_submit_button(
            "Sign In",
            use_container_width=True
        )

        if submitted:

            if not email.strip() or not password:
                st.error("Enter your email and password.")

            else:
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/login",
                        data={
                            "username": email.strip(),
                            "password": password
                        },
                        timeout=20
                    )

                    if response.status_code == 200:

                        data = response.json()
                        user = data.get("user", data)

                        if user.get("role") != "customer":
                            st.error("A customer account is required.")

                        elif not data.get("access_token"):
                            st.error("Authentication token missing.")

                        else:
                            st.session_state.customer_token = (
                                data["access_token"]
                            )

                            st.session_state.customer_email = (
                                user.get("email", email.strip())
                            )

                            st.session_state.messages = []

                            # Retrieve authenticated customer's profile.
                            profile_response = api_request(
                                "GET",
                                f"/customers/{st.session_state.customer_email}"
                            )

                            if profile_response.status_code == 200:
                                profile = profile_response.json()

                                st.session_state.customer_id = (
                                    profile["customer_id"]
                                )

                                st.rerun()

                            else:
                                handle_response_error(profile_response)

                    elif response.status_code in (400, 401):
                        st.error("Invalid email or password.")

                    else:
                        st.error(f"Login failed: {response.text}")

                except requests.RequestException:
                    st.error("Cannot connect to the Resolvia backend.")

    st.stop()


# ---------------- CUSTOMER DASHBOARD ----------------

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#080B18,#11152B);
    color: #F8FAFC;
}
[data-testid="stSidebar"] {
    background: #101426;
}
h1,h2,h3 {
    color: #A78BFA;
}
.stChatMessage {
    border: 1px solid #303653;
    border-radius: 12px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)


with st.sidebar:

    st.markdown("# ✦ RESOLVIA AI")
    st.markdown("### Customer Portal")
    st.divider()

    st.success("Customer logged in")
    st.caption(st.session_state.customer_email)

    st.markdown("### Services")
    st.markdown("""
    - AI customer support
    - Order tracking
    - Refund eligibility
    - Refund requests
    - Refund policy
    """)

    st.divider()

    if st.button("Logout", use_container_width=True):
        logout()


st.title("Welcome to Resolvia AI ✦")
st.write("Your intelligent customer support assistant.")


# ---------------- CUSTOMER ORDERS ----------------

with st.expander("My Orders", expanded=False):

    if st.button("Refresh Orders"):

        try:
            response = api_request(
                "GET",
                f"/customers/{st.session_state.customer_id}/orders"
            )

            if response.status_code == 200:
                st.session_state.orders = response.json()
            else:
                handle_response_error(response)

        except requests.RequestException:
            st.error("Unable to retrieve orders.")

    if st.session_state.orders:
        st.dataframe(
            st.session_state.orders,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Click Refresh Orders to retrieve your orders.")


# ---------------- REFUND REQUEST ----------------

with st.expander("Submit a Refund Request", expanded=False):

    st.write(
        "Select an order belonging to your account. "
        "The backend will verify refund eligibility."
    )

    order_id = st.number_input(
        "Order ID",
        min_value=1,
        step=1
    )

    requested_amount = st.number_input(
        "Requested amount (optional; 0 means full order amount)",
        min_value=0.0,
        step=100.0
    )

    if st.button("Submit Refund Request", type="primary"):

        payload = {"order_id": int(order_id)}

        if requested_amount > 0:
            payload["requested_amount"] = requested_amount

        try:
            response = api_request(
                "POST",
                "/refunds/request",
                json=payload
            )

            if response.status_code in (200, 201):
                result = response.json()

                if result.get("success", True):
                    st.success(
                        result.get(
                            "message",
                            "Refund request submitted."
                        )
                    )
                    st.json(result)
                else:
                    st.error(result.get("message", "Refund request failed."))
            else:
                handle_response_error(response)

        except requests.RequestException:
            st.error("Unable to submit refund request.")


# ---------------- CHAT HISTORY ----------------

st.divider()
st.subheader("Chat with Resolvia AI")

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ---------------- AUTHENTICATED AI CHAT ----------------

prompt = st.chat_input("Ask about orders, refunds or policies...")

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner("Resolvia AI is thinking..."):

            try:
                response = api_request(
                    "POST",
                    "/agent/chat",
                    json={"message": prompt}
                )

                if response.status_code == 200:

                    result = response.json()
                    answer = result.get(
                        "response",
                        "The agent did not return a response."
                    )

                    if isinstance(answer, dict):
                        answer = answer.get(
                            "message",
                            str(answer)
                        )

                    answer = str(answer)

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                else:
                    handle_response_error(response)

            except requests.RequestException:
                st.error("Unable to connect to the AI agent.")


st.caption("RESOLVIA AI | Secure Customer Support Platform")
