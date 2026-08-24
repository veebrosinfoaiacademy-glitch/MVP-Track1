from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.models.financial_dataset import FinancialDataset
from app.services.financial_data_service import FinancialDataError, FinancialDataService, json_safe

CANONICAL_FIELDS = [
    "period",
    "company",
    "revenue",
    "gross_profit",
    "operating_income",
    "net_income",
    "assets",
    "liabilities",
    "cash",
    "debt",
]
NUMERIC_FIELDS = ["revenue", "gross_profit", "operating_income", "net_income", "assets", "liabilities", "cash", "debt"]


class FinancialAnalyticsError(ValueError):
    pass


class FinancialAnalyticsService:
    def __init__(self, data_service: FinancialDataService | None = None) -> None:
        self.data_service = data_service or FinancialDataService()

    def metadata(self, dataset: FinancialDataset) -> dict:
        return json.loads(dataset.column_metadata or "{}")

    def mapping(self, dataset: FinancialDataset) -> dict[str, str]:
        return json.loads(dataset.column_mapping or "{}")

    def columns(self, dataset: FinancialDataset) -> list[str]:
        metadata = self.metadata(dataset)
        return [column["name"] for column in metadata.get("columns", [])]

    def validate_mapping(self, dataset: FinancialDataset, mapping: dict[str, str | None]) -> dict[str, str]:
        available = set(self.columns(dataset))
        clean: dict[str, str] = {}
        for field, column in mapping.items():
            if field not in CANONICAL_FIELDS or column in (None, ""):
                continue
            if column not in available:
                raise FinancialAnalyticsError(f"Mapped column '{column}' does not exist in dataset.")
            clean[field] = column
        return clean

    def preview(self, dataset: FinancialDataset, limit: int, offset: int, sheet_name: str | None = None) -> dict:
        df = self.data_service.read_dataframe(dataset, sheet_name=sheet_name)
        sliced = df.iloc[offset : offset + limit]
        rows = [{str(key): json_safe(value) for key, value in row.items()} for row in sliced.to_dict(orient="records")]
        return {"columns": [str(column) for column in df.columns], "rows": rows, "total_rows": len(df)}

    def summary(self, dataset: FinancialDataset) -> dict:
        df = self.data_service.read_dataframe(dataset)
        mapping = self.mapping(dataset)
        metrics: dict[str, Any] = {}
        for field in NUMERIC_FIELDS:
            column = mapping.get(field)
            if not column:
                continue
            series = self._numeric(df[column], field)
            if series.dropna().empty:
                metrics[field] = None
                continue
            metrics[field] = {
                "latest": self._latest(series),
                "total": float(series.sum()),
                "average": float(series.mean()),
                "minimum": float(series.min()),
                "maximum": float(series.max()),
            }
        return {"metrics": metrics, "ratios": self._ratios(metrics)}

    def trend(self, dataset: FinancialDataset, metric: str) -> list[dict[str, Any]]:
        mapping = self.mapping(dataset)
        if metric not in NUMERIC_FIELDS or metric not in mapping:
            raise FinancialAnalyticsError(f"Metric '{metric}' is not mapped.")
        if "period" not in mapping:
            raise FinancialAnalyticsError("Period column must be mapped to calculate trends.")
        df = self.data_service.read_dataframe(dataset)
        values = self._numeric(df[mapping[metric]], metric)
        trend_df = pd.DataFrame({"period": df[mapping["period"]].astype(str), "value": values}).dropna(subset=["value"])
        if trend_df.empty:
            raise FinancialAnalyticsError("No numeric values available for trend calculation.")
        trend_df = trend_df.groupby("period", as_index=False)["value"].sum().sort_values("period")
        return [{"period": str(row["period"]), "value": float(row["value"])} for _, row in trend_df.iterrows()]

    def comparison(self, dataset: FinancialDataset) -> list[dict[str, Any]]:
        mapping = self.mapping(dataset)
        if "company" not in mapping:
            raise FinancialAnalyticsError("Company column must be mapped for comparison.")
        metric_fields = [field for field in NUMERIC_FIELDS if field in mapping]
        if not metric_fields:
            raise FinancialAnalyticsError("At least one numeric metric must be mapped for comparison.")
        df = self.data_service.read_dataframe(dataset)
        work = pd.DataFrame({"company": df[mapping["company"]].astype(str)})
        for field in metric_fields:
            work[field] = self._numeric(df[mapping[field]], field)
        grouped = work.groupby("company", dropna=True)[metric_fields].sum(numeric_only=True).reset_index()
        return [
            {"company": row["company"], **{field: float(row[field]) if pd.notna(row[field]) else None for field in metric_fields}}
            for _, row in grouped.iterrows()
        ]

    def insights(self, dataset: FinancialDataset) -> list[str]:
        insights: list[str] = []
        summary = self.summary(dataset)
        metrics = summary["metrics"]
        mapping = self.mapping(dataset)

        if "revenue" in mapping and "period" in mapping:
            try:
                data = self.trend(dataset, "revenue")
                if len(data) >= 2 and data[-2]["value"] != 0:
                    growth = (data[-1]["value"] - data[-2]["value"]) / data[-2]["value"]
                    direction = "increased" if growth >= 0 else "decreased"
                    insights.append(
                        f"Revenue {direction} by {abs(growth) * 100:.1f}% from {data[-2]['period']} to {data[-1]['period']}."
                    )
            except FinancialAnalyticsError:
                pass

        net_income = metrics.get("net_income")
        if isinstance(net_income, dict) and net_income.get("latest") is not None and net_income["latest"] < 0:
            insights.append(f"Latest reported net income is negative at {net_income['latest']:.2f}.")

        assets = metrics.get("assets")
        liabilities = metrics.get("liabilities")
        if isinstance(assets, dict) and isinstance(liabilities, dict):
            if assets.get("latest") and liabilities.get("latest") and liabilities["latest"] > assets["latest"]:
                insights.append(
                    f"Latest liabilities ({liabilities['latest']:.2f}) exceed reported assets ({assets['latest']:.2f})."
                )

        ratios = summary["ratios"]
        if ratios.get("net_margin") is not None:
            insights.append(f"Latest net margin is {ratios['net_margin'] * 100:.1f}%.")
        return insights

    def _numeric(self, series: pd.Series, field: str) -> pd.Series:
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.dropna().empty:
            raise FinancialAnalyticsError(f"Mapped field '{field}' does not contain numeric data.")
        return numeric

    def _latest(self, series: pd.Series) -> float | None:
        clean = series.dropna()
        return float(clean.iloc[-1]) if not clean.empty else None

    def _ratios(self, metrics: dict[str, Any]) -> dict[str, float | None]:
        latest = {
            field: value.get("latest") if isinstance(value, dict) else None
            for field, value in metrics.items()
        }
        return {
            "net_margin": self._safe_div(latest.get("net_income"), latest.get("revenue")),
            "debt_to_assets": self._safe_div(latest.get("debt"), latest.get("assets")),
            "liabilities_to_assets": self._safe_div(latest.get("liabilities"), latest.get("assets")),
        }

    def _safe_div(self, numerator: float | None, denominator: float | None) -> float | None:
        if numerator is None or denominator in (None, 0):
            return None
        return float(numerator / denominator)
