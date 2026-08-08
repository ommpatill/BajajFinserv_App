
import streamlit as st


def apply_styles():
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1400px;
            padding-top: 1rem;
            padding-bottom: 2rem;
        }

        .hero {
            padding: 1.25rem 1.5rem;
            border-radius: 16px;
            background: linear-gradient(135deg, #09203f, #155d8c);
            color: white;
            margin-bottom: 1rem;
        }

        .hero-title {
            font-size: 1.7rem;
            font-weight: 750;
        }

        .hero-subtitle {
            margin-top: .3rem;
            opacity: .86;
            font-size: .9rem;
        }

        .metric-card {
            padding: .9rem 1rem;
            border: 1px solid #dfe6ee;
            border-radius: 14px;
            background: #ffffff;
        }

        .metric-label {
            color: #64748b;
            font-size: .72rem;
            font-weight: 700;
            text-transform: uppercase;
        }

        .metric-value {
            color: #111827;
            font-size: 1.35rem;
            font-weight: 750;
            margin-top: .25rem;
        }

        .metric-sub {
            color: #64748b;
            font-size: .72rem;
        }

        .recommendation-card {
            padding: 1rem;
            border: 1px solid #dbe5ef;
            border-radius: 14px;
            background: #f8fafc;
        }

        /* Keep native Streamlit chat readable. */
        [data-testid="stChatMessage"] {
            border-radius: 14px;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )
