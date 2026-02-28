"""Data loading and synthetic data generation for returns fraud dashboard."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd


BASE_COLUMNS = [
    "user_id",
    "order_id",
    "purchase_date",
    "return_date",
    "item_category",
    "item_price",
    "refund_status",
]


def _generate_synthetic_data(n_users: int = 300, seed: int = 42) -> pd.DataFrame:
    """Generate a synthetic transaction dataset if no CSV is provided.

    The synthetic data roughly mimics realistic e-commerce return behavior,
    with a small subset of users exhibiting suspiciously high return rates
    and unusually fast returns.
    """

    rng = np.random.default_rng(seed)

    user_ids = [f"U{1000 + i}" for i in range(n_users)]

    rows = []
    now = datetime.utcnow()

    # Choose some users to be high-risk
    high_risk_users = set(rng.choice(user_ids, size=max(5, n_users // 20), replace=False))

    for user_id in user_ids:
        # Base order count
        base_orders = rng.integers(5, 40)

        if user_id in high_risk_users:
            # Fraud-like behavior: many orders and very high return rate
            n_orders = int(base_orders * rng.uniform(1.5, 3.0))
            return_prob = rng.uniform(0.7, 0.95)
            avg_return_days = rng.uniform(0.5, 3.0)
        else:
            n_orders = base_orders
            return_prob = rng.uniform(0.1, 0.35)
            avg_return_days = rng.uniform(5.0, 14.0)

        for _ in range(n_orders):
            order_id = f"O{rng.integers(10_000, 99_999)}"
            days_ago = int(rng.integers(0, 365))
            purchase_date = now - timedelta(days=days_ago)

            # Item price distribution: log-normal-like
            price = float(np.round(np.exp(rng.normal(4, 0.7)), 2))  # ~ $20-$150

            categories = [
                "Electronics",
                "Fashion",
                "Home",
                "Beauty",
                "Sports",
                "Toys",
            ]
            item_category = rng.choice(categories)

            returned = rng.random() < return_prob
            if returned:
                # Return shortly after purchase
                ret_days = max(0, rng.normal(avg_return_days, 1.5))
                return_date = purchase_date + timedelta(days=float(ret_days))
                refund_status = rng.choice(["approved", "pending", "rejected"], p=[0.8, 0.15, 0.05])
            else:
                return_date = None
                refund_status = "not_returned"

            rows.append(
                {
                    "user_id": user_id,
                    "order_id": order_id,
                    "purchase_date": purchase_date.date().isoformat(),
                    "return_date": return_date.date().isoformat() if return_date else None,
                    "item_category": item_category,
                    "item_price": price,
                    "refund_status": refund_status,
                }
            )

    df = pd.DataFrame(rows, columns=BASE_COLUMNS)
    return df


def load_transactions(csv_path: Optional[str] = None) -> pd.DataFrame:
    """Load transaction logs from CSV, or generate synthetic data if missing.

    Args:
        csv_path: Optional path to a CSV file containing transaction logs.

    Returns:
        A pandas DataFrame with the expected transaction schema.
    """

    if csv_path and os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = _generate_synthetic_data()

    # Ensure all required columns exist
    missing = [col for col in BASE_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in transactions data: {missing}")

    # Basic cleaning
    df = df.copy()
    df["purchase_date"] = pd.to_datetime(df["purchase_date"])

    if df["return_date"].notna().any():
        df["return_date"] = pd.to_datetime(df["return_date"])
    else:
        df["return_date"] = pd.NaT

    df["item_price"] = pd.to_numeric(df["item_price"], errors="coerce").fillna(0.0)

    return df
