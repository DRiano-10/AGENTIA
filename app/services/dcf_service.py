from __future__ import annotations

from typing import Any, Mapping

from app.valuation.dcf import DCFInputs, run_fcff_dcf


class DCFService:
    """Service layer for deterministic V1 FCFF DCF execution."""

    def run_dcf(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Validate a DCF payload and return the canonical valuation result."""
        assumptions = DCFInputs.from_mapping(payload)
        return run_fcff_dcf(assumptions)
