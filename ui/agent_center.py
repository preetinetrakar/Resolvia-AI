
import streamlit as st
import pandas as pd
from datetime import datetime

from app.agents.workflow import run_resolvia

st.set_page_config(
    page_title="Resolvia AI | Agent Center",
    page_icon="✦",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: #090d1b;
    color: #f8fafc;
    font-family: Inter, sans-serif;
}

section[data-testid="stSidebar"] {
    background: #11182b;
}

.agent-card {
    background: linear-gradient(145deg,#19223a,#121a2d);
    border: 1px solid #35405f;
    border-radius: 16px;
    padding: 20px;
    min-height: 145px;
}

.agent-title {
    font-size: 17px;
    font-weight: 700;
    color: #ffffff;
}

.agent-desc {
    color: #aab8d1;
    font-size: 13px;
}

.hero {
    background: linear-gradient(110deg,#292052,#123047);
    padding: 28px;
    border-radius: 18px;
    border: 1px solid #51417d;
}
</style>
""", unsafe_allow_html=True)


if "agent_history" not in st.session_state:
    st.session_state.agent_history = []


st.markdown("""
<div class="hero">
<h1>✦ Agent Intelligence Center</h1>
<p>Monitor and interact with the Resolvia AI multi-agent system.</p>
</div>
""", unsafe_allow_html=True)

st.write("")

agents = [
    ("🧠", "Supervisor Agent", "Classifies and routes customer requests."),
    ("💬", "Support Agent", "Handles customer conversations using Gemini."),
    ("📚", "Policy Agent", "Retrieves policy information using RAG."),
    ("💳", "Refund Agent", "Checks eligibility and creates refund requests."),
    ("🔌", "MCP Tool Layer", "Connects agents to backend tools."),
    ("🛡️", "Human Approval", "Keeps refund decisions under administrator control.")
]

st.subheader("Agent Architecture")

columns = st.columns(3)

for index, (icon, name, description) in enumerate(agents):
    with columns[index % 3]:
        st.markdown(
            f"""
            <div class="agent-card">
                <h2>{icon}</h2>
                <div class="agent-title">{name}</div>
                <p class="agent-desc">{description}</p>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write("")


st.divider()

st.subheader("Run Agent Workflow")

message = st.text_area(
    "Enter a customer request",
    placeholder="Example: What is the refund policy?"
)

if st.button("▶ Execute Agent Workflow", type="primary"):

    if not message.strip():
        st.warning("Please enter a customer request.")

    else:
        with st.spinner("Agents are processing your request..."):

            try:
                result = run_resolvia(message)

                if hasattr(result, "__await__"):
                    import asyncio
                    result = asyncio.run(result)

                st.session_state.agent_history.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "request": message,
                    "result": str(result)
                })

                st.success("Workflow execution completed.")

                st.markdown("### Agent Response")
                st.write(result)

            except Exception as error:
                st.error(f"Workflow failed: {error}")


st.divider()

st.subheader("Execution History")

if st.session_state.agent_history:

    df = pd.DataFrame(st.session_state.agent_history)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No workflow executions recorded in this session.")

st.caption("RESOLVIA AI • AGENT INTELLIGENCE CENTER")
