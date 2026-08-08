
import streamlit as st
from dotenv import load_dotenv

load_dotenv(".env")

from src.config import CUSTOMER_DATA_PATH
from src.data.customer_repository import CustomerRepository
from src.services.fund_service import FundService
from src.services.chat_service import ChatService
from src.services.recommendation_service import RecommendationService
from src.services.loan_service import LoanService

from src.ui.styles import apply_styles
from src.ui.auth import render_login
from src.ui.sidebar import render_sidebar
from src.ui.dashboard import render_loan_snapshot
from src.ui.chat import render_chat
from src.ui.cross_sell import render_cross_sell


st.set_page_config(
    page_title="Bajaj Finserv AI Assistant",
    page_icon="🏦",
    layout="wide",
)

apply_styles()


@st.cache_resource
def get_services():
    repo = CustomerRepository(CUSTOMER_DATA_PATH)
    fund = FundService()
    chat = ChatService(repo, fund)
    recommendation = RecommendationService(repo)
    loan = LoanService(repo)
    return repo, chat, recommendation, loan


repo, chat_service, recommendation_service, loan_service = get_services()


if "customer" not in st.session_state:
    st.session_state.customer = None

if "messages" not in st.session_state:
    st.session_state.messages = []


if st.session_state.customer is None:
    render_login(repo)
    st.stop()


customer = st.session_state.customer

render_sidebar(customer)

st.markdown(
    f"""
    <div class="hero">
        <div class="hero-title">Bajaj Finserv AI Assistant</div>
        <div class="hero-subtitle">
            Good to see you, {customer['name']} · Secure customer session
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_loan_snapshot(loan_service, customer)

st.divider()

chat_col, insight_col = st.columns([1.7, 1], gap="large")

with chat_col:
    render_chat(chat_service, customer)

with insight_col:
    render_cross_sell(recommendation_service, customer)

st.divider()

st.caption(
    "Customer-scoped data • Factsheet-grounded fund answers • "
    "Explainable recommendations • Observable responses"
)
