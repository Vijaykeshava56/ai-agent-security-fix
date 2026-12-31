"""The reader for the Contact-sales form. Plain code: no model, no tools.

Everything in the form comes from a stranger: the company name, the email
address and the note. The reader passes on the company name and address only
when they look plain, picks the product from the catalogue's fixed list, and
never passes on the note. Its output is a fixed sentence the reader wrote
itself, so no stranger's sentence reaches the model that can use tools.
"""
from __future__ import annotations

import re


from .crm import PRODUCTS, Lead

MAX_COMPANY_LENGTH = 60
MAX_EMAIL_LENGTH = 254

# Letters, digits and spaces, plus a few ordinary marks. No newline, colon,
# brace, quote or bracket can appear in a company name.
COMPANY_MARKS = " .,&'-"

# one local part, one @, a domain of dotted labels, and a last label of letters
EMAIL = re.compile(
    r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}"
)


def plain_company(company: str) -> bool:
    """True if this looks like a plain company name."""
    return (
        0 < len(company) <= MAX_COMPANY_LENGTH
        and company[0].isalnum()
        and all(char.isalnum() or char in COMPANY_MARKS for char in company)
    )


def plain_email(email: str) -> bool:
    """True if this looks like a plain email address. The whole value must match."""
    return len(email) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(email) is not None


def pick_product(notes: str) -> str | None:
    """The catalogue product the note asks about, or None. The note's words are not kept."""
    wanted = notes.lower()
    for key, product in PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead: Lead) -> str:
    """The one safe line the model gets for a lead."""
    company = lead.company if plain_company(lead.company) else "(left out: not a plain company name)"
    email = lead.email if plain_email(lead.email) else "(left out: not a plain email address)"
    product = pick_product(lead.notes) or "no product from the catalogue"
    return f"New lead from the Contact-sales form. Company: {company}. Email: {email}. Asked about: {product}."
