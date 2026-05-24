"""KPI agent — flags threshold breaches and explains impact.

Skeleton: simple threshold-based detection over the supplied series.
Step 3 swaps in z-score / EWMA detectors and an LLM-generated narrative.
"""
from __future__ import annotations

from agents.base import BaseAgent
from backend.app.schemas import KPIAnomaly, KPIRequest, KPIResponse


# Conservative defaults; real thresholds will come from a KPI catalog.
_DEFAULT_THRESHOLDS: dict[str, float] = {
    "rrc_setup_success_rate": 98.0,
    "handover_success_rate": 97.0,
    "erab_drop_rate": 1.0,
    "prb_utilization": 85.0,
    "dl_throughput_mbps": 5.0,
}


def _severity(kpi: str, value: float, threshold: float) -> str:
    delta = abs(value - threshold) / max(threshold, 1e-6)
    if delta > 0.30:
        return "critical"
    if delta > 0.15:
        return "major"
    if delta > 0.05:
        return "minor"
    return "warning"


class KPIAgent(BaseAgent):
    name = "kpi"

    async def run(self, req: KPIRequest) -> KPIResponse:
        trace = self.trace()
        thresholds = {**_DEFAULT_THRESHOLDS, **(req.thresholds or {})}
        anomalies: list[KPIAnomaly] = []

        for s in req.series:
            threshold = thresholds.get(s.name)
            if threshold is None or not s.values:
                continue
            for ts, v in zip(s.timestamps, s.values):
                breached = (
                    v < threshold if "rate" in s.name or "throughput" in s.name else v > threshold
                )
                if breached:
                    anomalies.append(
                        KPIAnomaly(
                            kpi=s.name,
                            timestamp=ts,
                            value=v,
                            threshold=threshold,
                            severity=_severity(s.name, v, threshold),
                            explanation=(
                                f"{s.name}={v:.2f} breached threshold {threshold:.2f} "
                                f"at {ts.isoformat()}"
                            ),
                        )
                    )

        trace.add(
            "scan",
            f"checked {len(req.series)} series, {len(anomalies)} threshold breaches",
        )

        narrative = (
            f"Detected {len(anomalies)} KPI anomalies across {len(req.series)} series."
            if anomalies
            else "All supplied KPI series are within configured thresholds."
        )

        return KPIResponse(
            anomalies=anomalies,
            narrative=narrative,
            citations=[],
            latency_ms=0.0,
        )
