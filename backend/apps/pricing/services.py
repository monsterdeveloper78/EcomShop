from apps.core.money import apply_gross_margin_target, apply_percentage_markup
from .models import PricingRule


def evaluate_pricing_rule(cost_toman: int, rule: PricingRule) -> int:
    if cost_toman < 0:
        raise ValueError("cost_toman cannot be negative")

    if rule.rule_type == PricingRule.RuleType.FIXED_MARKUP:
        price = cost_toman + rule.fixed_amount_toman
    elif rule.rule_type == PricingRule.RuleType.PERCENT_MARKUP:
        price = apply_percentage_markup(cost_toman, rule.percent_value)
    elif rule.rule_type == PricingRule.RuleType.TARGET_MARGIN:
        price = apply_gross_margin_target(cost_toman, rule.percent_value)
    elif rule.rule_type == PricingRule.RuleType.COMBINED:
        price = apply_percentage_markup(cost_toman, rule.percent_value) + rule.fixed_amount_toman
    else:
        raise ValueError("نوع قانون قیمت‌گذاری نامعتبر است.")

    floor = cost_toman + rule.min_profit_toman
    return max(price, floor)
