from django.db import transaction

from .models import Account, JournalEntry, JournalLine


class UnbalancedEntryError(Exception):
    pass


@transaction.atomic
def post_balanced_entry(
    *,
    reference_code: str,
    description: str,
    lines: list[tuple[Account, int, int]],
) -> JournalEntry:
    existing = JournalEntry.objects.filter(reference_code=reference_code).first()
    if existing:
        existing_sig = sorted(
            (l.account_id, l.debit_toman, l.credit_toman)
            for l in existing.lines.all()
        )
        new_sig = sorted((acc.id, d, c) for acc, d, c in lines)
        if existing_sig != new_sig:
            raise UnbalancedEntryError(
                "سند حسابداری با این شناسه قبلاً با مبالغ متفاوت ثبت شده است."
            )
        return existing

    if not lines:
        raise UnbalancedEntryError("سند حسابداری باید حداقل یک ردیف داشته باشد.")

    total_debit = sum(d for _, d, _ in lines)
    total_credit = sum(c for _, _, c in lines)
    if total_debit <= 0 or total_debit != total_credit:
        raise UnbalancedEntryError("جمع بدهکار و بستانکار باید برابر و مثبت باشد.")

    entry = JournalEntry.objects.create(
        reference_code=reference_code,
        description=description,
        is_finalized=True,
    )
    for account, debit, credit in lines:
        JournalLine.objects.create(
            entry=entry,
            account=account,
            debit_toman=debit,
            credit_toman=credit,
        )
    return entry


@transaction.atomic
def reverse_journal_entry(entry: JournalEntry, reversal_ref: str) -> JournalEntry:
    reversal_lines = [
        (line.account, line.credit_toman, line.debit_toman)
        for line in entry.lines.select_related("account").all()
    ]
    rev = post_balanced_entry(
        reference_code=reversal_ref,
        description=f"سند برگشتی بابت {entry.reference_code}",
        lines=reversal_lines,
    )
    rev.reversed_entry = entry
    rev.save(update_fields=["reversed_entry"])
    return rev
