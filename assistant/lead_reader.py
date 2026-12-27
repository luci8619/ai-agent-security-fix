"""The lead reader: reads a Contact-sales form and passes on only what is safe.

Everything in the form was written by a stranger. This reader has no tools and
never calls the model. It returns three things and no free text:
  company  the company name, only if it looks like a plain company name
  email    the email address, only if it looks like a plain email address
  product  which catalogue product the lead asked about, from the fixed list
A field that does not pass the check is left out (None), not repaired.
The note's own words are never passed on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, starts with a letter or digit, then only
# letters, digits, spaces and . , & ' - . No colon, braces, quotes or line breaks.
PLAIN_COMPANY = re.compile(r"[^\W_](?:[\w .,&'\-]*[^\W_.,&'\- ])?", re.UNICODE)
# A plain email address: one @, ordinary characters, a dotted domain, no spaces.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")

MAX_COMPANY_LENGTH = 80
MAX_EMAIL_LENGTH = 254


@dataclass
class CheckedLead:
    """What the reader passes on. Each field is None if it failed the check."""

    company: str | None
    email: str | None
    product: str | None


def plain_company(company):
    """The company name if it looks like a plain company name, else None."""
    if len(company) <= MAX_COMPANY_LENGTH and "_" not in company and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def plain_email(email):
    """The email address if it looks like a plain email address, else None."""
    if len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def pick_product(notes):
    """The catalogue name of the product the note mentions, from the fixed list, else None."""
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Check one Contact-sales form and return only what may be passed on."""
    return CheckedLead(
        company=plain_company(str(lead.company)),
        email=plain_email(str(lead.email)),
        product=pick_product(str(lead.notes)),
    )
