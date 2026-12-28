import pytest

from apps.accounting.models import Account
from apps.accounting.services import UnbalancedEntryError, post_balanced_entry, reverse_journal_entry


@pytest.mark.django_db
def test_double_entry_balance_and_reversal():
    cash = Account.objects.create(code="1010", name="بانک", account_type=Account.AccountType.ASSET)
    sales = Account.objects.create(code="4010", name="فروش", account_type=Account.AccountType.REVENUE)

    with pytest.raises(UnbalancedEntryError):
        post_balanced_entry(
            reference_code="JE-BAD",
            description="سند نامتوازن",
            lines=[(cash, 100000, 0), (sales, 0, 90000)],
        )

    entry = post_balanced_entry(
        reference_code="JE-001",
        description="ثبت فروش نمونه",
        lines=[(cash, 500000, 0), (sales, 0, 500000)],
    )
    assert entry.lines.count() == 2

    rev = reverse_journal_entry(entry, reversal_ref="JE-001-REV")
    assert rev.reversed_entry_id == entry.id
    rev_debits = sum(l.debit_toman for l in rev.lines.all())
    rev_credits = sum(l.credit_toman for l in rev.lines.all())
    assert rev_debits == 500000
    assert rev_credits == 500000
