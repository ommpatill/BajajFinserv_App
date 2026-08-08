
import streamlit as st


def render_loan_snapshot(loan_service, customer):
    try:
        loan = loan_service.get_loan_summary(
            customer["mobile"],
            customer["lan"],
        )
    except Exception:
        return

    if not loan:
        return

    fields = [
        ("Outstanding", f"₹{loan['outstanding_principal']:,}", "Remaining principal"),
        ("Monthly EMI", f"₹{loan['emi_amount']:,}", "Scheduled payment"),
        ("Tenure", f"{loan['remaining_tenure_months']} months", "Remaining"),
        ("Status", str(loan.get("loan_status", "Active")), "Account state"),
    ]

    cols = st.columns(4)

    for col, (label, value, sub) in zip(cols, fields):
        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                    <div class="metric-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
