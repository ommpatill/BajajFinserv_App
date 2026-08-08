from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd


REQUIRED_COLUMNS = {
    "MobileNo",
    "Name",
    "LAN",
    "Loan_amount",
    "Interest",
    "Tenure",
    "Principal_amount",
    "Loan_type",
    "DPD_30",
    "DPD_90",
    "App_score",
    "Imputed_Income",
    "Loan_status",
    "Disbursement_date",
    "EMI_amount",
    "Age",
    "Gender",
    "Employment_type",
}


@dataclass(frozen=True)
class CustomerIdentity:
    mobile_no: str
    lan: str
    name: str


class CustomerRepository:
    """Read-only access layer for the customer dataset.

    All application services should use this repository instead of accessing
    the CSV directly. This keeps customer scoping in one place.
    """

    def __init__(self, csv_path: Path) -> None:
        self.csv_path = Path(csv_path)
        self._df = self._load()

    @staticmethod
    def _normalize_mobile(value: object) -> str:
        text = str(value).strip()
        if text.endswith(".0"):
            text = text[:-2]
        return text

    def _load(self) -> pd.DataFrame:
        df = pd.read_csv(self.csv_path, dtype={"MobileNo": "string", "LAN": "string"})
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"Customer dataset is missing columns: {sorted(missing)}")

        df["MobileNo"] = df["MobileNo"].map(self._normalize_mobile)
        df["LAN"] = df["LAN"].astype("string").str.strip()
        df["Disbursement_date"] = pd.to_datetime(
            df["Disbursement_date"], format="%d-%m-%Y", errors="coerce"
        )

        if df.duplicated(["MobileNo", "LAN"]).any():
            duplicate_count = int(df.duplicated(["MobileNo", "LAN"]).sum())
            raise ValueError(
                "Mobile number + LAN must identify one record; "
                f"found {duplicate_count} duplicate pairs"
            )

        return df

    @property
    def size(self) -> int:
        return len(self._df)

    def authenticate(self, mobile_no: str, lan: str) -> Optional[CustomerIdentity]:
        """Authenticate a customer against the supplied mobile + LAN pair."""
        mobile = self._normalize_mobile(mobile_no)
        lan_value = str(lan).strip()

        matches = self._df[
            (self._df["MobileNo"] == mobile) & (self._df["LAN"] == lan_value)
        ]

        if matches.empty:
            return None

        row = matches.iloc[0]
        return CustomerIdentity(
            mobile_no=mobile,
            lan=lan_value,
            name=str(row["Name"]),
        )

    def get_loan(self, mobile_no: str, lan: str) -> Optional[dict]:
        """Return only the authenticated customer's loan record."""
        mobile = self._normalize_mobile(mobile_no)
        lan_value = str(lan).strip()
        matches = self._df[
            (self._df["MobileNo"] == mobile) & (self._df["LAN"] == lan_value)
        ]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()

    def get_customer_profile(self, mobile_no: str, lan: str) -> Optional[dict]:
        """Return profile fields needed by recommendation logic."""
        row = self.get_loan(mobile_no, lan)
        if row is None:
            return None

        return {
            "name": row["Name"],
            "mobile_no": self._normalize_mobile(row["MobileNo"]),
            "lan": row["LAN"],
            "age": row["Age"],
            "gender": row["Gender"],
            "employment_type": row["Employment_type"],
            "income": row["Imputed_Income"],
            "app_score": row["App_score"],
            "loan_type": row["Loan_type"],
            "loan_amount": row["Loan_amount"],
            "interest": row["Interest"],
            "tenure": row["Tenure"],
            "principal_amount": row["Principal_amount"],
            "loan_status": row["Loan_status"],
            "dpd_30": row["DPD_30"],
            "dpd_90": row["DPD_90"],
            "disbursement_date": row["Disbursement_date"],
            "emi_amount": row["EMI_amount"],
        }
