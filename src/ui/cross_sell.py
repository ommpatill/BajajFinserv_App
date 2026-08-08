
import streamlit as st


def render_cross_sell(service, customer):
    st.subheader("🎯 Smart Cross-sell")
    st.caption("Explainable customer suitability")

    try:
        rec = service.recommend(
            customer["mobile"],
            customer["lan"],
        )
    except Exception as exc:
        st.error(f"Recommendation unavailable: {exc}")
        return

    if not rec.get("eligible"):
        st.info("No cross-sell recommendation for this customer.")
        st.caption(rec.get("reason", "Suitability threshold not met."))
        return

    st.success("Customer suitable for cross-sell")

    st.markdown(
        f"""
        <div class="recommendation-card">
            <small>RECOMMENDED OPPORTUNITY</small>
            <h3>{rec.get('recommendation', 'Mutual Fund')}</h3>
            <p>{rec.get('reason', '')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Customer strengths")
    for strength in rec.get("customer_strengths", []):
        st.markdown(f"✅ {strength}")

    st.markdown("#### Why this fund")
    st.info(rec.get("why_this_fund", "Information unavailable."))

    rules = rec.get("rules", {})
    if rules:
        with st.expander("🧠 Explainable decision logic"):
            for rule, passed in rules.items():
                label = rule.replace("_", " ").title()
                st.write(
                    f"{'🟢' if passed else '⚪'} "
                    f"**{label}** — {'PASS' if passed else 'NOT MET'}"
                )
