import re
import time

import ollama


class ChatService:
    """
    Central conversation router.

    Important design rule:
    - Loan facts come from structured customer data.
    - Fund facts come from the supplied factsheet through RAG.
    - General conversation goes to the local LLM.
    """

    GENERAL_MODEL = "qwen2.5:0.5b-instruct"

    LOAN_TERMS = {
        "loan",
        "emi",
        "installment",
        "payment",
        "balance",
        "outstanding",
        "owe",
        "owed",
        "principal",
        "tenure",
        "repayment",
        "repay",
        "overdue",
        "dpd",
        "loan status",
        "interest rate",
        "interest",
        "roi",
        "account",
    }

    FUND_TERMS = {
        "fund",
        "mutual fund",
        "mutual",
        "sip",
        "investment",
        "invest",
        "return",
        "returns",
        "risk",
        "small cap",
        "large cap",
        "mid cap",
        "equity",
        "benchmark",
        "nav",
        "expense ratio",
        "fund manager",
        "portfolio",
        "scheme",
        "exit load",
        "aum",
        "dividend",
        "idcw",
    }

    def __init__(self, repository, fund_service):
        self.repo = repository
        self.fund_service = fund_service

    # ========================================================
    # MAIN ENTRY POINT
    # ========================================================

    def answer(self, mobile_no, lan, question):
        started = time.perf_counter()

        question = (question or "").strip()

        if not question:
            return self._result(
                "general",
                "I'm here! Ask me anything about your loan account or the mutual funds covered by the factsheet.",
                started,
            )

        intent = self.classify(question)

        # ----------------------------------------------------
        # LOAN
        # ----------------------------------------------------

        if intent == "loan":
            answer = self._answer_loan(
                mobile_no,
                lan,
                question,
            )

            return {
                "intent": "loan",
                "answer": answer,
                "sources": [],
                "model": "Structured Customer Data",
                "latency_ms": round(
                    (time.perf_counter() - started) * 1000,
                    2,
                ),
                "input_tokens": 0,
                "output_tokens": 0,
            }

        # ----------------------------------------------------
        # MUTUAL FUNDS
        # ----------------------------------------------------

        if intent == "fund":
            result = self.fund_service.answer(question)

            # Never allow stale/wrong intent from another service.
            result["intent"] = "fund"

            return result

        # ----------------------------------------------------
        # EVERYTHING ELSE
        # ----------------------------------------------------

        return self._general_chat(
            question,
            started,
        )

    # ========================================================
    # INTENT CLASSIFICATION
    # ========================================================

    def classify(self, question):
        q = question.lower().strip()

        loan_score = self._keyword_score(
            q,
            self.LOAN_TERMS,
        )

        fund_score = self._keyword_score(
            q,
            self.FUND_TERMS,
        )

        # Financial routing wins only when there is
        # actual financial terminology.
        if loan_score > fund_score and loan_score > 0:
            return "loan"

        if fund_score > loan_score and fund_score > 0:
            return "fund"

        return "general"

    @staticmethod
    def _keyword_score(text, terms):
        score = 0

        for term in terms:
            if term in text:
                # Multi-word matches carry slightly more weight.
                score += 2 if " " in term else 1

        return score

    # ========================================================
    # GENERAL CONVERSATION
    # ========================================================

    def _general_chat(self, question, started):

        system_prompt = """
You are the Bajaj Finserv AI Assistant.

You are friendly, concise and conversational.

You can:
- have normal casual conversations
- answer simple general questions
- explain concepts
- respond to greetings
- respond to jokes or silly questions
- answer simple arithmetic
- explain what you can help with

Important:
Do NOT invent Bajaj Finserv customer financial information.
Do NOT invent mutual-fund facts.
For customer loan information or specific mutual-fund facts,
the application has separate governed data sources.

If the user asks something unrelated to finance, you can still
respond naturally instead of saying "I can't answer".

Keep responses short and natural.
"""

        try:
            response = ollama.chat(
                model=self.GENERAL_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": question,
                    },
                ],
                options={
                    "temperature": 0.4,
                    "num_predict": 180,
                },
            )

            answer = response["message"]["content"].strip()

            if not answer:
                answer = (
                    "I'm here 😊 Ask me something and I'll do my best to help."
                )

            return {
                "intent": "general",
                "answer": answer,
                "sources": [],
                "model": self.GENERAL_MODEL,
                "latency_ms": round(
                    (time.perf_counter() - started) * 1000,
                    2,
                ),
                "input_tokens": response.get(
                    "prompt_eval_count",
                    0,
                ),
                "output_tokens": response.get(
                    "eval_count",
                    0,
                ),
            }

        except Exception:
            # Even if Ollama temporarily fails, NEVER leave
            # the user with an empty response.
            return self._result(
                "general",
                (
                    "I'm here to help 😊 "
                    "You can ask me about your loan, "
                    "mutual funds, or just chat with me."
                ),
                started,
            )

    # ========================================================
    # LOAN
    # ========================================================

    def _answer_loan(
        self,
        mobile_no,
        lan,
        question,
    ):
        record = self._get_customer_record(
            mobile_no,
            lan,
        )

        if record is None:
            return (
                "I couldn't retrieve your authenticated loan "
                "account information."
            )

        record = self._as_dict(record)

        q = question.lower()

        # Exact business concepts first.
        mappings = [
            (
                [
                    "emi",
                    "installment",
                    "monthly payment",
                    "monthly emi",
                ],
                [
                    "emi",
                    "emi_amount",
                    "installment",
                    "monthly_emi",
                ],
            ),
            (
                [
                    "outstanding",
                    "balance",
                    "owe",
                    "owed",
                    "amount left",
                    "principal left",
                ],
                [
                    "outstanding",
                    "outstanding_principal",
                    "balance",
                    "remaining_principal",
                ],
            ),
            (
                [
                    "tenure",
                    "months left",
                    "remaining months",
                    "loan end",
                    "loan finish",
                    "when will my loan end",
                ],
                [
                    "tenure",
                    "remaining_tenure",
                    "remaining_tenure_months",
                    "months_remaining",
                ],
            ),
            (
                [
                    "repayment",
                    "repay",
                    "overdue",
                    "behind",
                    "dpd",
                ],
                [
                    "dpd",
                    "repayment",
                    "repayment_status",
                    "payment_status",
                    "overdue",
                ],
            ),
            (
                ["loan status", "account status"],
                [
                    "loan_status",
                    "account_status",
                    "status",
                ],
            ),
            (
                ["interest rate", "interest", "roi"],
                [
                    "interest_rate",
                    "interest",
                    "roi",
                ],
            ),
        ]

        for question_terms, field_terms in mappings:

            if any(
                term in q
                for term in question_terms
            ):
                matches = self._find_fields(
                    record,
                    field_terms,
                )

                if matches:
                    return "\n\n".join(
                        f"**{self._label(key)}:** "
                        f"{self._format(value)}"
                        for key, value in matches[:2]
                    )

        # If the question is genuinely about the loan
        # but we don't know the requested field, explain
        # what is available rather than returning nonsense.
        return (
            "I can help with your loan details such as "
            "outstanding balance, EMI, remaining tenure, "
            "repayment status, loan status and interest rate."
        )

    # ========================================================
    # CUSTOMER RECORD
    # ========================================================

    def _get_customer_record(
        self,
        mobile_no,
        lan,
    ):
        """
        Supports the repository method names used by the project.
        """

        methods = [
            "get_customer_profile",
            "get_customer",
            "find_customer",
            "get_record",
        ]

        for method_name in methods:

            method = getattr(
                self.repo,
                method_name,
                None,
            )

            if method is None:
                continue

            try:
                result = method(
                    mobile_no,
                    lan,
                )

                if result is not None:
                    return result

            except TypeError:
                # Some repository implementations may
                # accept only one identifier.
                try:
                    result = method(mobile_no)

                    if result is not None:
                        return result

                except Exception:
                    pass

            except Exception:
                pass

        return None

    @staticmethod
    def _as_dict(record):

        if isinstance(record, dict):
            return record

        try:
            return vars(record)
        except Exception:
            return {}

    # ========================================================
    # FIELD HELPERS
    # ========================================================

    @staticmethod
    def _find_fields(record, field_terms):

        matches = []

        for key, value in record.items():

            normalized_key = (
                str(key)
                .lower()
                .replace("-", "_")
                .replace(" ", "_")
            )

            for term in field_terms:

                normalized_term = (
                    term
                    .lower()
                    .replace(" ", "_")
                )

                if normalized_term in normalized_key:
                    matches.append(
                        (key, value)
                    )
                    break

        return matches

    @staticmethod
    def _label(key):

        text = str(key).replace(
            "_",
            " ",
        )

        text = re.sub(
            r"(?<!^)(?=[A-Z])",
            " ",
            text,
        )

        return text.strip().title()

    @staticmethod
    def _format(value):

        if value is None:
            return "Not available"

        text = str(value)

        if text.lower() in {
            "nan",
            "none",
            "null",
        }:
            return "Not available"

        return text

    # ========================================================
    # FALLBACK RESULT
    # ========================================================

    @staticmethod
    def _result(
        intent,
        answer,
        started,
    ):
        return {
            "intent": intent,
            "answer": answer,
            "sources": [],
            "model": "Conversation Router",
            "latency_ms": round(
                (time.perf_counter() - started) * 1000,
                2,
            ),
            "input_tokens": 0,
            "output_tokens": 0,
        }