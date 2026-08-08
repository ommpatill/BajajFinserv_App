
import streamlit as st


def render_login(repo):
    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">🏦 Bajaj Finserv AI Assistant</div>
            <div class="hero-subtitle">
                Secure customer self-service and intelligent financial assistance
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1, 1])

    with left:
        st.subheader("Secure Login")

        mobile = st.text_input(
            "Registered mobile number",
            placeholder="Enter mobile number",
        )

        lan = st.text_input(
            "Loan account number",
            placeholder="Enter LAN",
        )

        if st.button("Login", type="primary", use_container_width=True):
            identity = repo.authenticate(mobile, lan)

            if identity:
                st.session_state.customer = {
                    "mobile": identity.mobile_no,
                    "lan": identity.lan,
                    "name": identity.name,
                }
                st.session_state.messages = []
                st.rerun()
            else:
                st.error("Invalid customer credentials.")

    with right:
        st.subheader("What the assistant can do")
        st.info(
            "💬 Loan account chat\n\n"
            "📚 Factsheet-grounded mutual-fund Q&A\n\n"
            "🎯 Explainable cross-sell suitability\n\n"
            "🎤 Voice interaction\n\n"
            "📊 Response observability"
        )
