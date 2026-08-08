
import streamlit as st


def render_sidebar(customer):
    with st.sidebar:
        st.markdown("## 🏦 Bajaj Finserv")
        st.success(f"Signed in as {customer['name']}")
        st.caption(f"LAN: {customer['lan']}")

        st.divider()

        st.markdown("### Capabilities")
        st.markdown(
            "- 💬 Natural-language chat\n"
            "- 🎤 Voice transcription\n"
            "- 🔐 Customer loan data\n"
            "- 📚 Factsheet RAG\n"
            "- 🎯 Cross-sell intelligence"
        )

        st.divider()

        if st.button("🗑️ Clear chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

        if st.button("Logout", use_container_width=True):
            st.session_state.clear()
            st.rerun()
