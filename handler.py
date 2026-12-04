import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from datetime import datetime, timezone
from typing import Dict, Any, Optional

class MLFullLogisticsAuditor:
    """Core domain logic for Mercado Livre Full Logistics Arbitrage."""
    
    TAX_RATES = {"simples_nacional": Decimal("0.06"), "lucro_presumido": Decimal("0.16")}
    PREMIUM_FEE = Decimal("0.19")
    CLASSIC_FEE = Decimal("0.11")
    FIXED_COST_TIER = Decimal("6.00")
    WEIGHT_SURCHARGE_PER_KG = Decimal("15.00")

    @staticmethod
    def calculate_tax(revenue: Decimal, regime: str) -> Decimal:
        rate = MLFullLogisticsAuditor.TAX_RATES.get(regime, Decimal("0.10"))
        return (revenue * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def get_storage_penalty(days: int, weight: float) -> Decimal:
        if days <= 30: return Decimal("0.00")
        penalty_rate = Decimal("0.02") * Decimal(str(weight))
        return (Decimal(str(days - 30)) * penalty_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def validate_payload(payload: dict, required_keys: list):
        for key in required_keys:
            if key not in payload:
                raise ValueError(f"Missing required key: {key}")

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes domain-specific logistics reconciliation actions."""
    valid_actions = ["reconcile_fulfillment_fees", "detect_weight_discrepancy_penalties", "calculate_net_payout_per_sku"]
    
    if action not in valid_actions:
        return {"error": "Unknown action", "action": action}

    try:
        if action == "reconcile_fulfillment_fees":
            MLFullLogisticsAuditor.validate_payload(payload, ["storage_days", "actual_weight_kg"])
            penalty = MLFullLogisticsAuditor.get_storage_penalty(payload["storage_days"], payload["actual_weight_kg"])
            return {"action": action, "penalty": float(penalty), "status": "reconciled"}

        elif action == "detect_weight_discrepancy_penalties":
            MLFullLogisticsAuditor.validate_payload(payload, ["declared_weight_kg", "actual_weight_kg"])
            diff = max(Decimal("0"), Decimal(str(payload["actual_weight_kg"])) - Decimal(str(payload["declared_weight_kg"])))
            return {"discrepancy_kg": float(diff), "surcharge_estimate": float(diff * MLFullLogisticsAuditor.WEIGHT_SURCHARGE_PER_KG)}

        elif action == "calculate_net_payout_per_sku":
            MLFullLogisticsAuditor.validate_payload(payload, ["revenue"])
            rev = Decimal(str(payload["revenue"]))
            regime = payload.get("tax_regime", "simples_nacional")
            fee = rev * MLFullLogisticsAuditor.PREMIUM_FEE
            tax = MLFullLogisticsAuditor.calculate_tax(rev, regime)
            fixed = MLFullLogisticsAuditor.FIXED_COST_TIER if payload.get("include_fixed_cost_tier") else Decimal("0")
            net = rev - fee - tax - fixed
            return {"revenue": float(rev), "fees": float(fee), "tax": float(tax), "net_payout": float(net)}
            
    except (TypeError, ValueError, InvalidOperation) as e:
        raise ValueError(f"Invalid payload for {action}: {str(e)}")
    return {}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes incoming Mercado Livre webhooks."""
    handled_events = ["orders/paid", "invoice.payment_failed", "order.created"]
    
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}

    result = {}
    if event_type == "orders/paid":
        result = execute_action("calculate_net_payout_per_sku", {
            "revenue": payload.get("total_amount", 0),
            "tax_regime": "simples_nacional",
            "include_fixed_cost_tier": True
        }, tenant_ctx)

    return {
        "handled": True,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": result
    }

def sync_api_client(tenant_ctx: dict) -> Optional[dict]:
    """Helper for authenticated API calls if access_token is present."""
    token = tenant_ctx.get("access_token")
    if not token:
        return None
    return {"status": "ready", "auth_header": f"Bearer {token}"}