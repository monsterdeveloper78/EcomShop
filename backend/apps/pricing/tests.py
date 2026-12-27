from decimal import Decimal
import pytest
from django.core.management import call_command

from apps.catalog.models import CanonicalProduct
from apps.pricing.models import PricingRule
from apps.pricing.services import evaluate_pricing_rule, select_pricing_rule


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


@pytest.mark.django_db
def test_pricing_rule_precedence_product_over_category_over_global():
    call_command("seed_demo_data")
    product = CanonicalProduct.objects.first()

    g_rule = PricingRule.objects.create(
        name="قانون سراسری",
        scope=PricingRule.Scope.GLOBAL,
        percent_value=Decimal("10"),
    )
    assert select_pricing_rule(product).id == g_rule.id

    c_rule = PricingRule.objects.create(
        name="قانون دسته‌بندی",
        scope=PricingRule.Scope.CATEGORY,
        category=product.category,
        percent_value=Decimal("12"),
    )
    assert select_pricing_rule(product).id == c_rule.id

    p_rule = PricingRule.objects.create(
        name="قانون محصول",
        scope=PricingRule.Scope.PRODUCT,
        product=product,
        percent_value=Decimal("18"),
    )
    assert select_pricing_rule(product).id == p_rule.id
