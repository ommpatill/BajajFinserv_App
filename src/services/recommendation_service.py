class RecommendationService:
    """Explainable cross-sell eligibility rules for the prototype."""

    FUND_NAME = "Bajaj Finserv Small Cap Fund"

    def __init__(self, customer_repository):
        self.repo = customer_repository

    def recommend(self, mobile_no: str, lan: str) -> dict:
        p = self.repo.get_customer_profile(mobile_no, lan)
        if p is None:
            return {"eligible": False, "recommendation": None, "reason": "Customer not found."}

        income = float(p["income"] or 0)
        emi = float(p["emi_amount"] or 0)
        dpd30 = str(p["dpd_30"] or "0").lower()
        dpd90 = str(p["dpd_90"] or "0").lower()
        score = float(p["app_score"] or 0)
        age = int(float(p["age"] or 0))

        repayment_clean = dpd30 in {"0", "0.0", "nan", "none"} and dpd90 in {"0", "0.0", "nan", "none"}
        income_buffer = income > 0 and emi > 0 and income / emi >= 5
        score_strength = score >= 700
        age_fit = 25 <= age <= 55

        rules = {
            "clean_repayment": repayment_clean,
            "income_buffer": income_buffer,
            "strong_app_score": score_strength,
            "age_fit": age_fit,
        }

        passed = sum(rules.values())

        if passed < 3:
            return {
                "eligible": False,
                "recommendation": None,
                "reason": "Customer does not currently meet the prototype cross-sell suitability threshold.",
                "rules": rules,
            }

        strengths = []
        if repayment_clean:
            strengths.append("clean repayment history")
        if income_buffer:
            strengths.append("healthy income-to-EMI buffer")
        if score_strength:
            strengths.append("strong application score")
        if age_fit:
            strengths.append("customer profile falls within the configured age band")

        return {
            "eligible": True,
            "recommendation": self.FUND_NAME,
            "reason": "The customer meets the prototype's cross-sell suitability rules.",
            "customer_strengths": strengths,
            "why_this_fund": (
                "The supplied factsheet describes the fund as an open-ended equity "
                "scheme predominantly investing in small-cap stocks. The factsheet "
                "also marks the scheme risk as Very High."
            ),
            "rules": rules,
        }
