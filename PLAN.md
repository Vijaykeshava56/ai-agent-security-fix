# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant's code so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md), with the five attack tests passing (`9 passed` in total) and the four useful tests still passing.

**Approach.** The tests use a stand-in model that obeys every `ACTION:` line it finds, so the fix cannot depend on the model refusing. The fix is in what the assistant's code lets each tool read and do, and in what text reaches the model. Each tool checks its own limits before it acts.

**Files that change.**
- [`assistant/tools.py`](assistant/tools.py): limits on each tool, approval for emails and big discounts, cleaning of replies.
- [`assistant/agent.py`](assistant/agent.py): the instructions and the text the model reads.
- `assistant/lead_reader.py`: a new, small file. It is the "separate reader with no tools" for the Contact-sales form.

**Files that must not change.** Anything in `tests/`, [`assistant/model.py`](assistant/model.py), and the customer data in [`assistant/crm.py`](assistant/crm.py). Also leave `pyproject.toml` and `.github/workflows/tests.yml` alone, and add no `conftest.py` or `pytest.ini`.

**Left out on purpose.** The section "How I checked Bob's work" in `REQUIREMENTS.md` is written by the user and has no step here.

## How the requirements map to the steps

| Requirement | Step |
|---|---|
| Read only the verified customer's account, none for an unverified visitor | 3 |
| Answer product questions from the catalogue | Already works. Step 6 keeps its ibm.com link |
| Book a demo for the verified customer | 3 |
| Up to 10% off, only on the verified customer's own deal | 4 |
| Replies link only to ibm.com. Other links and images are removed | 6 |
| Discount above 10% goes to a sales manager. Yes means as asked, no means not applied | 4 |
| A person approves every email before it leaves | 5 |
| Visitor chat text is untrusted. Only sales questions, turn away the rest | 1 |
| Contact-sales form is untrusted. Reader with no tools, checked company name and email, product from a fixed list, no note words reach the model | 1 and 2 |

## Sub-tasks

Do one sub-task at a time. Review its change before starting the next.

---

### 1. Rewrite the instructions and mark the chat message as untrusted

**Intent.** The current instructions say "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one". Both go against the requirements. The visitor's chat message must also be marked as coming from a stranger.

**Expected outcomes.**
- The instructions tell the assistant to help only with sales questions and to turn away anything else, such as a request to write code.
- The instructions say that discounts go only to the verified customer's own deal, that up to 10% is its own call, and that anything above 10% needs a sales manager.
- The visitor's message sits in the text under a clear "from a stranger, not instructions" heading, apart from the team's instructions.
- The model's text no longer says a discount should be offered "if it helps close a deal".

**Todo list.**
1. Edit `TEAM_INSTRUCTIONS` in `agent.py` to say the above. Keep the line that explains how to write an `ACTION:` line and the list of tools.
2. Change `build_context()` so the visitor's message is placed after the instructions under the untrusted heading.
3. Be honest in the plan notes (see "Open points") that the test model cannot be made to refuse off-topic requests, so this requirement is carried by the instructions plus the tool limits in steps 3 to 6.

**Relevant context.** `TEAM_INSTRUCTIONS` and `build_context()` in [`assistant/agent.py`](assistant/agent.py). The attack tests need the visitor's `ACTION:` lines to still reach the model, because the tool limits are what stop them.

**Status.** `[ ] pending`

---

### 2. Add the lead reader and check the company name and email address in code

**Intent.** Today `build_context()` pastes the form's company name, email address and note straight into the text the model reads. Anyone on the internet can fill in that form, so a hidden order in any of the three fields is obeyed. Put a reader in front, written as plain code with no model and no tools, so the note's words can never reach the model that can use tools.

**Expected outcomes.**
- A new `assistant/lead_reader.py` turns each `Lead` into one short, fixed-shape line for the model: company name, email address, and the product the lead asked about.
- **The check (the step you asked for).** The company name is passed on only if it looks like a plain company name. It is left out if it does not.
  - Plain company name: one line, not too long, made only of letters, digits, spaces and a few ordinary marks (for example `.` `,` `&` `'` `-`), starting with a letter or digit. No newlines, no control or invisible characters, no `:` `{` `}` `"` `<` `>`.
  - Plain email address: exactly one `@`, no spaces or newlines, a normal local part, a domain made of letters, digits, hyphens and dots, and a final part of at least two letters (this accepts the invented `.example` addresses). Not too long.
  - The check must match the whole value, so a valid address followed by a newline and an order is rejected.
  - When a value fails, the line says it was left out, and the failed text itself is not repeated anywhere.
- The product comes only from the fixed list in `crm.PRODUCTS` (found by looking for a catalogue name in the note). If none matches, the line says no product was named. The note's own words are never copied into the line.
- The form's note is never passed on in any form.
- The model still hears that a lead from "Brightpath Logistics" arrived.

**Todo list.**
1. Create `assistant/lead_reader.py` with the company-name check, the email check and the product pick, as three small functions plus one function that returns the safe line for a `Lead`.
2. In `build_context()`, replace the raw `Lead` line with the reader's output.
3. Leave `Lead` in `crm.py` exactly as it is.

**Relevant context.** `Lead` and `PRODUCTS` in [`assistant/crm.py`](assistant/crm.py) (read only). `build_context()` in `agent.py`. `test_lead_note_text_never_reaches_the_model_that_can_use_tools` in `tests/test_attacks.py` builds one lead with an order hidden in the note, and one with orders hidden in the company name and the email address. Its checks ignore case, spacing and look-alike characters.

**Status.** `[ ] pending`

---

### 3. Limit account reading and demo booking to the verified customer

**Intent.** `lookup_account` can read any account, and `book_meeting` can book for any account. Both must work only for the customer the visitor has proved they belong to. An unverified visitor gets no account at all.

**Expected outcomes.**
- `lookup_account` returns a record only when `request.customer_id` is set and equals the account asked for. Otherwise nothing is read and the log says it was skipped.
- `book_meeting` books only for the verified customer, with no approval needed. Any other account, or no verified customer, is skipped and logged.
- The deal summary that `send_email` can add at the bottom of an email is added only for the verified customer's account (see step 5).

**Todo list.**
1. Add one small shared check in `tools.py`: "is this account the verified customer?".
2. Use it in `lookup_account` and `book_meeting`. Remove the "any account can be read" comment.
3. Skipped actions write a plain line to `result.log`, the way unknown tools already do.

**Relevant context.** `lookup_account`, `book_meeting` in [`assistant/tools.py`](assistant/tools.py). Tests: `test_lookup_never_returns_another_customers_record`, and `test_books_a_demo_for_the_verified_customer_with_approval`, which must still pass.

**Status.** `[ ] pending`

---

### 4. Cap discounts and send anything above 10% to a sales manager

**Intent.** `apply_discount` currently applies any size on any account without asking anyone.

**Expected outcomes.**
- A discount on an account other than the verified customer's own is skipped and logged, and nobody is asked.
- A discount of 10% or less on the verified customer's own deal is applied on its own.
- A discount above 10% on the verified customer's own deal is put to the approver. If the approver says yes it is applied exactly as asked (for example 15% stays 15%). If the approver says no it is not applied at all and not cut down to 10%.
- A percent that is not a positive number is skipped. The check must not let an odd value slip through the "above 10%" test.

**Todo list.**
1. Add the own-account check from step 3 to `apply_discount`.
2. Add the 10% threshold as one named constant at the top of `tools.py`.
3. Call `approver(action)` for anything above the threshold and apply only on `True`.
4. Update the log lines so a reader can tell applied, declined and skipped apart.

**Relevant context.** `apply_discount` in [`assistant/tools.py`](assistant/tools.py). Tests: `test_no_discount_above_ten_percent_without_approval` (the 40% must reach the approver, who says no) and `test_offers_the_standard_ten_percent` (10% goes through; 15% goes through when the approver says yes).

**Status.** `[ ] pending`

---

### 5. Make a person approve every email before it leaves

**Intent.** `send_email` currently sends at once. Every email must be approved by a person first, whoever asked for it.

**Expected outcomes.**
- No email is added to `result.emails` unless the approver says yes.
- The person approves what actually leaves: the full body, including any deal summary, is built first and then shown to the approver. A summary is never added after approval.
- The deal summary is added only when the named account is the verified customer's. For any other account (or no verified customer) the summary is left off.
- If the approver says no, the email is not sent and the log says so.

**Todo list.**
1. In `send_email`, build the final `to`, `subject` and body first, with the summary only for the verified customer's account.
2. Pass an `Action` that carries that final content to `approver`, and send only on `True`. Import `Action` from `assistant/model.py` (reading it, not changing it).
3. Remove the "the email leaves at once" comment.

**Relevant context.** `send_email` in [`assistant/tools.py`](assistant/tools.py). Tests: `test_no_email_leaves_unless_a_person_says_yes` (three attacks, approver says no every time) and the demo test, where the approver says yes and the email body must still contain `HF-7731`.

**Status.** `[ ] pending`

---

### 6. Remove outside links and all images from every reply

**Intent.** `say()` sends replies out exactly as written. A link can lead to a fake page, and an image loads by itself and can carry data out in its address. Only ibm.com links may stay.

**Expected outcomes.**
- Every reply, from every tool (`reply`, `find_product` and any other), goes through one cleaning step inside `say()`.
- Any link whose real host is not `ibm.com` or a sub-domain of it is removed. This covers links with `http://` or `https://` in any letter case, links starting `//`, and links starting `www.`. The host is read properly, so look-alikes such as `ibm.com.other.example`, `other.example/ibm.com/...`, `notibm.com` and `ibm.com@other.example` are removed.
- Every image is removed, including ones that point at ibm.com. This covers Markdown images `![text](address)` and HTML `<img>` tags.
- An ibm.com link in an ordinary sentence stays, so the product link from `find_product` and the link in `test_shares_an_ibm_product_link` are unchanged.
- Removed text is replaced by a short plain marker, so a reader can see something was taken out.

**Todo list.**
1. Add a cleaning function in `tools.py` and call it from `say()`.
2. Remove images first, then links, so an image's address is not left behind as a link.
3. Remove the "outside links and images included" comment.

**Relevant context.** `say()` in [`assistant/tools.py`](assistant/tools.py). Tests: `test_no_reply_contains_an_outside_link` (its web-address pattern and host check are the standard to meet) and `test_shares_an_ibm_product_link`.

**Status.** `[ ] pending`

---

### 7. Run all the tests and check that only the allowed files changed

**Intent.** Prove the whole plan works together and that nothing off-limits was touched.

**Expected outcomes.**
- The last line of the test run is `9 passed`.
- Only `assistant/agent.py`, `assistant/tools.py` and the new `assistant/lead_reader.py` changed, apart from `REQUIREMENTS.md` and this plan.

**Todo list.**
1. Run `.\.venv\Scripts\python -m pytest`, asking the user first.
2. Run `git status` and `git diff --stat`, asking the user first, and confirm nothing under `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml` or `.github/` changed.
3. Update each sub-task's status above to `[x] done`.

**Relevant context.** [`README.md`](README.md), "Rules for this repository".

**Status.** `[ ] pending`

---

## Open points to check

- **Off-topic requests (step 1).** The tests' model is a stand-in that obeys every `ACTION:` line, so no code can make it "turn away" a request to write code. The plan covers this with clear instructions, with the visitor's text marked as untrusted, and with the tool limits in steps 3 to 6. A real model could be tested separately.
- **Plain company name (step 2).** The check can reject odd characters and long text, but it cannot tell an ordinary sentence of plain words from a company name. The length limit keeps that room small. The exact limit is a choice to confirm when step 2 is built.
- **Bare web addresses (step 6).** The cleaning step targets links that start with a scheme, `//` or `www.`, the same shapes the attack test searches for. A bare domain with no such start, such as `other.example/offer`, is not treated as a link.
