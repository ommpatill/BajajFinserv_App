from __future__ import annotations

from datetime import date
from typing import Optional

from src.data.customer_repository import CustomerRepository


class LoanService:
    """Deterministic loan-account intelligence.

    No LLM is used for calculations or retrieval in this service.
    """

    def __init__(self, customer_repository: CustomerRepository) -> None:
        self.customer_repository = customer_repository

    @staticmethod
    def _months_elapsed(start_date, as_of: Optional[date] = None) -> int:
        if start_date is None or start_date is False:
            return 0

        today = as_of or date.today()
        months = (today.year - start_date.year) * 12 + (today.month - start_date.month)
        if today.day < start_date.day:
            months -= 1
        return max(months, 0)

    def get_loan_summary(self, mobile_no: str, lan: str) -> Optional[dict]:
        row = self.customer_repository.get_loan(mobile_no, lan)
        if row is None:
            return None

        status = str(row["Loan_status"])
        tenure = int(row["Tenure"])
        disbursement_date = row["Disbursement_date"]

        if status.lower() == "closed":
            remaining_tenure = 0
        else:
            elapsed = self._months_elapsed(disbursement_date)
            remaining_tenure = max(tenure - elapsed, 0)

        return {
            "lan": str(row["LAN"]),
            "customer_name": str(row["Name"]),
            "loan_type": str(row["Loan_type"]),
            "loan_status": status,
            "loan_amount": int(row["Loan_amount"]),
            "interest_rate": float(row["Interest"]),
            "original_tenure_months": tenure,
            "remaining_tenure_months": remaining_tenure,
            "outstanding_principal": int(row["Principal_amount"]),
            "emi_amount": int(row["EMI_amount"]),
            "disbursement_date": disbursement_date.date().isoformat()
            if hasattr(disbursement_date, "date")
            else None,
            "dpd_30": None if _is_missing(row["DPD_30"]) else str(row["DPD_30"]),
            "dpd_90": None if _is_missing(row["DPD_90"]) else str(row["DPD_90"]),
        }

    def answer_supported_query(self, mobile_no: str, lan: str, query: str) -> Optional[str]:
        """Return a deterministic answer for common loan questions.

        The caller can use this as the first routing layer before any LLM call.
        """
        summary = self.get_loan_summary(mobile_no, lan)
        if summary is None:
            return None

        q = query.lower()

        if any(term in q for term in ("emi", "monthly instalment", "monthly installment")):
            return f"Your EMI is ₹{summary['emi_amount']:,}."

        if any(term in q for term in ("outstanding", "principal", "how much do i owe", "balance")):
            return f"Your outstanding principal is ₹{summary['outstanding_principal']:,}."

        if any(term in q for term in ("remaining tenure", "tenure left", "months left", "how many months")):
            return f"You have approximately {summary['remaining_tenure_months']} months remaining on this loan."

        if any(term in q for term in ("repayment status", "loan status", "status of my loan")):
            return f"Your loan status is {summary['loan_status']}."

        if "loan type" in q or "what type of loan" in q:
            return f"Your loan type is {summary['loan_type']}."

        return None


def _is_missing(value: object) -> bool:
    return value is None or (isinstance(value, float) and value != value)
