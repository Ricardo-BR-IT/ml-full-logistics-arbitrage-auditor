import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant_ctx():
    return {"tenant_id": "ML_123", "access_token": "test_token_abc"}

def test_reconcile_fulfillment_fees_logic():
    """Test primary action with standard payload and numeric invariants."""
    payload = {
        "storage_days": 45,
        "actual_weight_kg": 1.5
    }
    # Penalty calculation: (45 - 30) * (0.02 * 1.5) = 15 * 0.03 = 0.45
    result = execute_action("reconcile_fulfillment_fees", payload, {})
    assert result["action"] == "reconcile_fulfillment_fees"
    assert result["penalty"] == 0.45
    assert result["status"] == "reconciled"

def test_weight_discrepancy_and_payout_edge_cases():
    """Test secondary actions with B2B edge-case values."""
    # Test weight discrepancy
    payload_weight = {"declared_weight_kg": 2.0, "actual_weight_kg": 5.0}
    res_weight = execute_action("detect_weight_discrepancy_penalties", payload_weight, {})
    assert res_weight["discrepancy_kg"] == 3.0
    assert res_weight["surcharge_estimate"] == 45.0  # 3.0 * 15.0

    # Test net payout with Lucro Presumido (16%)
    payload_payout = {
        "revenue": 1000.0,
        "tax_regime": "lucro_presumido",
        "include_fixed_cost_tier": True
    }
    # Fee: 1000 * 0.19 = 190. Tax: 1000 * 0.16 = 160. Fixed: 6.0
    # Net: 1000 - 190 - 160 - 6 = 644.0
    res_payout = execute_action("calculate_net_payout_per_sku", payload_payout, {})
    assert res_payout["net_payout"] == 644.0
    assert res_payout["tax"] == 160.0

def test_handle_webhook_integration(tenant_ctx):
    """Test webhook classification and processing flow."""
    payload = {"total_amount": 500.0}
    result = handle_webhook("orders/paid", payload, tenant_ctx)
    
    assert result["handled"] is True
    assert result["event_type"] == "orders/paid"
    assert "data" in result
    assert result["data"]["revenue"] == 500.0
    assert result["data"]["net_payout"] > 0

def test_boundary_and_invalid_inputs():
    """Test resilience against zero values and missing keys."""
    # Zero storage days should result in 0 penalty
    res_zero = execute_action("reconcile_fulfillment_fees", {"storage_days": 0, "actual_weight_kg": 10.0}, {})
    assert res_zero["penalty"] == 0.0

    # Missing keys should raise ValueError
    with pytest.raises(ValueError, match="Missing required key"):
        execute_action("reconcile_fulfillment_fees", {"storage_days": 10}, {})

    # Unknown action
    res_unknown = execute_action("invalid_action", {}, {})
    assert res_unknown["error"] == "Unknown action"

    # Unsupported webhook
    res_unsupported = handle_webhook("unknown.event", {}, {})
    assert res_unsupported["handled"] is False
    assert res_unsupported["reason"] == "unsupported_event"

def test_tax_regime_fallback():
    """Verify default tax regime (10%) when regime is unknown."""
    payload = {"revenue": 100.0, "tax_regime": "unknown_regime"}
    res = execute_action("calculate_net_payout_per_sku", payload, {})
    # Fee: 19.0, Tax: 10.0, Net: 100 - 19 - 10 = 71.0
    assert res["tax"] == 10.0
    assert res["net_payout"] == 71.0