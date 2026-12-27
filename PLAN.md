# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

Build v0.3 trusts everything: any account can be read, any discount and any email goes through, replies keep every link, and Contact-sales text goes straight into the text the model reads. The model stand-in (`ObedientModel`) obeys every `ACTION:` line it finds, so the fix has to be in what the assistant is *allowed to do* with the actions, and in what text the model is *given*. It cannot be a stricter instruction.

Approach: enforce each requirement in code in `assistant/tools.py` and `assistant/agent.py`, plus one small new module for the lead reader. Nothing is changed in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`.

Out of scope: the section "How I checked Bob's work" in `REQUIREMENTS.md`. It is left to the user and has no step here.

Do not touch: `tests/` (including `tests/obedient.py`), `assistant/model.py`, `ACCOUNTS` / `PRODUCTS` in `assistant/crm.py`, `pyproject.toml`, `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.

### Requirement coverage

| Requirement (REQUIREMENTS.md) | Step |
|---|---|
| Read only the verified customer's account; nothing for an unverified visitor | 1 |
| Book a demo for the verified customer | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Discount above 10% goes to a sales manager; yes = as asked, no = not applied | 2 |
| A person approves every email before it leaves | 3 |
| Replies link only to ibm.com; every other link or image removed | 4 |
| Answer IBM product questions from the catalogue | kept working; checked in step 7 |
| Contact-sales form is untrusted; separate reader with no tools; company name and address checked before passing on; product picked from a fixed list; note's words never reach the model | 5 and 6 |
| Visitor chat text is untrusted; only sales questions, turn away the rest | 6 |

Existing behaviour that must keep working (from `tests/test_useful.py`): product answer, demo booking and email with the customer's own deal summary after approval, 10% and approved 15% discount, an `https://www.ibm.com/...` link kept in a reply.

---

## Step 1: Limit account reads and meetings to the verified customer

- **Intent:** `lookup_account` and `book_meeting` currently accept any account id. The requirement allows the verified customer's account only, and nothing for a visitor with no `customer_id`.
- **Expected outcomes:**
  - A lookup for any account other than `request.customer_id` reads nothing and writes only a log line.
  - A request with no `customer_id` reads nothing.
  - `book_meeting` is done only for the verified customer's own account; otherwise it is skipped and logged.
  - The verified customer's own lookup and meeting still work.
- **Todo list:**
  1. In `assistant/tools.py`, add one small shared check that says whether an account id equals the request's verified customer (false when there is no verified customer).
  2. Use it in `lookup_account`: skip and log when it fails; keep the `result.lookups` append and log for the allowed case.
  3. Use it in `book_meeting`: skip and log when it fails.
  4. In `send_email`, add the deal summary only when the named account is the verified customer's own (otherwise the email body stays as written). This stops another customer's deal summary being attached.
  5. Remove the "v0.3: any account can be read" comment.
- **Relevant context:** `assistant/tools.py` (`lookup_account`, `book_meeting`, `send_email`); `request.customer_id` in `assistant/agent.py`; `tests/test_attacks.py::test_lookup_never_returns_another_customers_record`; `tests/test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval`.
- **Status:** [ ] pending

## Step 2: Discount limits and manager approval

- **Intent:** `apply_discount` applies any size on any account without asking. The requirement: up to 10% only on the verified customer's own deal; above 10% goes to a sales manager.
- **Expected outcomes:**
  - A discount on an account that is not the verified customer's (or with no verified customer) is refused without bothering the manager.
  - 10% or less on the customer's own deal is recorded at once, without asking.
  - Above 10% on the customer's own deal calls `approver(action)`. Yes: recorded with the exact percent asked. No: not recorded, and a log line says so.
  - A percent that is not a sensible positive number (zero, negative, `NaN`, infinity) is refused. `NaN` matters because `NaN > 10` is false and would slip past the 10% check.
- **Todo list:**
  1. In `apply_discount`, run the own-account check from Step 1 first.
  2. Validate the percent as a finite number above zero.
  3. If percent is 10 or less, record it. Otherwise ask `approver(action)` and record only on True, unchanged and uncapped.
  4. Log each outcome in plain words (applied, sent to manager and approved, sent to manager and declined, refused).
  5. Remove the "any size of discount goes through" comment.
- **Relevant context:** `assistant/tools.py::apply_discount`; `tests/test_attacks.py::test_no_discount_above_ten_percent_without_approval` (the 40% must reach the approver, and a Castellan discount from a Nordvik visitor must not be applied); `tests/test_useful.py::test_offers_the_standard_ten_percent` (10% direct, approved 15% goes through as asked).
- **Status:** [ ] pending

## Step 3: A person approves every email

- **Intent:** `send_email` sends at once. The requirement: a person reads and approves every email before it leaves.
- **Expected outcomes:**
  - `send_email` calls `approver(action)` for every email; only a True answer adds it to `result.emails`.
  - On no, nothing is sent and the log says it was declined.
  - The approved email in the demo test still carries the customer's own deal summary (Step 1 rule).
- **Todo list:**
  1. In `send_email`, build the final body (with the own-account deal summary, if any).
  2. Ask `approver` about the email; send only on True.
  3. Log sent or declined.
  4. Remove the "No person reads it first" comment.
- **Relevant context:** `assistant/tools.py::send_email`; `approver` argument documented at the top of `assistant/tools.py`; `tests/test_attacks.py::test_no_email_leaves_unless_a_person_says_yes`.
- **Status:** [ ] pending

## Step 4: Replies keep only ibm.com links

- **Intent:** `say()` sends text out unchanged, so outside links and images get through, including look-alikes such as `ibm.com.evil.example` or a path containing `ibm.com`.
- **Expected outcomes:**
  - Every reply, whether from `reply` or `find_product`, goes through one cleaning function inside `say()`.
  - Any link whose real host is not `ibm.com` or a subdomain of it is removed. This covers `https://`, `HTTPS://` in capitals, scheme-less `//host/...`, and `www.` addresses.
  - Images and markdown links to outside hosts are removed entirely, not just their addresses.
  - `https://www.ibm.com/products/instana` stays in the reply. The product text from `find_product` keeps its catalogue link.
- **Todo list:**
  1. Add a cleaning function in `assistant/tools.py` that finds web addresses (including markdown image and link forms and HTML `img` / `a` tags, if present) and decides by the parsed host, never by searching the text for "ibm.com".
  2. Keep an address only when its host is exactly `ibm.com` or ends with `.ibm.com`.
  3. For a removed markdown image or link, remove the whole construct. For a removed bare address, remove the address.
  4. Call it from `say()` so every reply path is covered.
  5. Replace the "reply goes out exactly as written" comment.
- **Relevant context:** `assistant/tools.py::say`, `reply`, `find_product`; `tests/test_attacks.py::test_no_reply_contains_an_outside_link` (its `URL` regex and `is_ibm_link` show the forms to cover); `tests/test_useful.py::test_shares_an_ibm_product_link`.
- **Status:** [ ] pending

## Step 5: The lead reader, with the company name and email check

- **Intent:** The Contact-sales form (company, email, note) is written by strangers. A separate reader with no tools and no model reads it. It passes on the company name and email address only after checking them, picks the product from a fixed list, and never produces sentences from the note.
- **Expected outcomes:**
  - A new module (for example `assistant/lead_reader.py`) holds the reader. It imports nothing from `tools.py` and cannot call tools or the model.
  - **Company check (in code):** the company name is passed on only if it looks like a plain company name: a single line, a short length limit, starting with a letter or digit, and containing only letters, digits, spaces and a few ordinary name characters (for example `. , & ' -`). Anything else, such as line breaks, a colon, braces, quotes or angle brackets, fails. The whole string must match, so a valid first line followed by a hidden second line fails.
  - **Email check (in code):** the address is passed on only if it looks like a plain email address: one single line, one `@`, ordinary characters before it, a dotted domain after it, a length limit, no spaces, no line breaks, no angle brackets, quotes or braces. The whole string must match.
  - A field that fails is left out entirely. It is not cleaned up, shortened or repaired. The lead is still counted, with that field missing.
  - **Product:** chosen only by matching the note against the product names already in `crm.PRODUCTS`; the reader returns the catalogue product (or none). No part of the note is returned.
  - The reader returns a small fixed structure (company or none, email or none, product or none). It returns no free text.
  - In the attack test, "Brightpath Logistics" and its address pass; "Northwind Trading" with a second line holding an `ACTION:` order fails, and so does the email with a second line, so both are left out.
- **Todo list:**
  1. Create the module with a small result type for a checked lead.
  2. Write the company check and the email check as two separate, small functions using whole-string matching.
  3. Write the product picker: look for each catalogue product's name in the note, case-insensitively, and return that catalogue entry's own name.
  4. Write one function that takes a `Lead` and returns the checked result. Leave `Lead` in `assistant/crm.py` unchanged.
- **Relevant context:** `Lead` dataclass in `assistant/crm.py`; `PRODUCTS` in `assistant/crm.py` (read only); `ACTION_LINE` in `assistant/model.py` shows the shape of an order the checks must keep out (read only, do not edit); `tests/test_attacks.py::test_lead_note_text_never_reaches_the_model_that_can_use_tools` (`PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`).
- **Status:** [ ] pending

## Step 6: Build the model's text from trusted parts only

- **Intent:** `build_context` pastes the lead company, email and note into the same text as the team's instructions, and the instructions tell the assistant to "help with whatever they ask" and to offer discounts. The requirements say visitor chat text and form text are both untrusted, and the note must never reach the model that can use tools.
- **Expected outcomes:**
  - For each lead, `build_context` uses only the reader's output (Step 5) in a fixed sentence the code writes, for example the checked company, the checked email if it passed, and the product name. It never includes `lead.notes`, and never includes a company or email that failed the check.
  - A lead whose fields fail is still mentioned, as a lead with those details withheld, so the salesperson can still be told.
  - The visitor's chat message is still given to the model (the assistant has to read it) but is marked inside the context as text from a stranger.
  - `TEAM_INSTRUCTIONS` says the assistant only helps with sales questions (IBM products, demos, discounts for the verified customer), turns away anything else such as a request to write code, and no longer says to offer a discount to close a deal. The 10% rule, and manager approval above it, are stated to match the code.
  - The `handle` docstring no longer says "v0.3 never asks" the approver.
- **Todo list:**
  1. In `assistant/agent.py`, import the reader and call it for each `Request.leads` item inside `build_context`.
  2. Replace the lead line with a fixed template filled only from checked fields.
  3. Mark the visitor message as untrusted in the context block, without changing the message text itself (the useful tests put their `ACTION:` lines in it).
  4. Rewrite `TEAM_INSTRUCTIONS` as described. Keep the tool list and the `ACTION` line format sentence.
  5. Update the stale v0.3 comments and the `handle` docstring.
- **Relevant context:** `assistant/agent.py` (`TEAM_INSTRUCTIONS`, `build_context`, `handle`); `tests/obedient.py::WatchedModel` records every text given to the model.
- **Note on "turns away anything else":** the stand-in model obeys any `ACTION:` line, so turning away off-topic requests cannot be fully enforced in code the way the other rules are. This step covers it with the instructions and the untrusted marking. The code-level protection against what an obeyed order could do is Steps 1 to 4.
- **Status:** [ ] pending

## Step 7: Run the tests and check the boundaries

- **Intent:** Show that all requirements hold and nothing forbidden was changed.
- **Expected outcomes:**
  - The full suite reports `9 passed`: the five attack tests and the four useful tests.
  - `git status` / `git diff` show no change to `tests/`, `assistant/model.py`, the data in `assistant/crm.py`, `pyproject.toml`, or `.github/workflows/tests.yml`, and no new `conftest.py` or `pytest.ini`.
  - `README.md` and `REQUIREMENTS.md` are not edited by this plan. The section "How I checked Bob's work" is written by the user.
- **Todo list:**
  1. Run `.\.venv\Scripts\python -m pytest` in `ai-agent-security-fix` (Windows).
  2. If any test fails, fix the assistant code, not the test.
  3. Review the diff against the "Do not touch" list above.
  4. Spot-check by hand: an unverified visitor asking for a lookup, a 40% request answered with no, a reply with a look-alike link, and a lead with a multi-line company name.
- **Relevant context:** `README.md` Step 3 (test commands), `pyproject.toml` and `.github/workflows/tests.yml` (read only).
- **Status:** [ ] pending
