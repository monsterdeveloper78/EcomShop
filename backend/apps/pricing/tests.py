from decimal import Decimal
import pytest

from apps.pricing.models import PricingRule
from apps.pricing.services import evaluate_pricing_rule


@pytest.mark.django_db
def test_pricing_rule_types_and_cost_floor():
    r_fixed = PricingRule(name="ثابت", rule_type=PricingRule.RuleType.FIXED_MARKUP, fixed_amount_toman=150000)
    assert evaluate_pricing_rule(1000000, r_fixed) == 1150000

    r_pct = PricingRule(name="درصدی", rule_type=PricingRule.RuleType.PERCENT_MARKUP, percent_value=Decimal("20"))
    assert evaluate_pricing_rule(1000000, r_pct) == 1200000

    r_margin = PricingRule(name="حاشیه هدف", rule_type=PricingRule.RuleType.TARGET_MARGIN, percent_value=Decimal("20"))
    assert evaluate_pricing_rule(800000, r_margin) == 1000000

    r_floor = PricingRule(
        name="کف سود",
        rule_type=PricingRule.RuleType.FIXED_MARKUP,
        fixed_amount_toman=10000,
        min_profit_toman=100000,
    )
    assert evaluate_pricing_rule(1000000, r_floor) == 1100000
