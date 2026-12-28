"""`python -m fakedocs.check` re-reads the files on disk and tests them.

It imports nothing from the generator, so a bug there cannot hide itself here.
Needs the `pdftotext` program (part of poppler).
"""

import json
import re
import subprocess
import sys
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from difflib import SequenceMatcher
from pathlib import Path

from pypdf import PdfReader

DATA = Path(__file__).resolve().parent.parent / "data"
MONTHS_AR = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
FOOTERS = {"en": ["SAMPLE - FAKE DATA"], "ar": ["عينة - بيانات وهمية"],
           # On left-to-right pages extraction swaps the two halves of the Arabic footer.
           "bi": ["SAMPLE - FAKE DATA", "عينة", "بيانات وهمية"]}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def clean(text):
    """PDF text carries invisible direction marks and vowel signs; drop them."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub("[\u200e\u200f\u202a-\u202e\u2066-\u2069\u064b-\u0652]", "", text)
    return " ".join(text.split())


def contains(text, phrase):
    """Compare without spaces: PDF extraction sometimes splits Arabic words."""
    return clean(phrase).replace(" ", "") in text.replace(" ", "")


def read_page(path, page, *crop):
    command = ["pdftotext", "-f", str(page), "-l", str(page), *crop, str(path), "-"]
    return clean(subprocess.run(command, capture_output=True, text=True, check=True).stdout)


def fils(value):
    return Decimal(value).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


class Documents:
    """The files on disk, loaded once."""

    def __init__(self):
        self.facts = json.loads((DATA / "facts.json").read_text(encoding="utf-8"))
        self.key = json.loads((DATA / "answer_key.json").read_text(encoding="utf-8"))
        self.pdfs = {p.stem: p for p in sorted((DATA / "pdfs").glob("*.pdf"))}
        self.pages = {name: [read_page(path, n + 1) for n in range(len(PdfReader(path).pages))]
                      for name, path in self.pdfs.items()}
        self.invoices = {i["id"]: i for i in self.facts["invoices"]}
        self.contracts = {c["id"]: c for c in self.facts["contracts"]}
        self.cases = {c["case"]: c for c in self.key["planted_cases"]}

    def text(self, name):
        return " ".join(self.pages[name])

    def paid(self, invoice_id):
        return sum((Decimal(p["amount"]) for p in self.facts["payments"]
                    if p["invoice_id"] == invoice_id), Decimal(0))


def check_count(d):
    require(len(d.pdfs) == 20, f"found {len(d.pdfs)} PDFs")
    require(set(d.pdfs) == set(d.invoices) | set(d.contracts), "file names do not match facts")
    require(len(d.invoices) == 15 and len(d.contracts) == 5, "need 15 invoices and 5 contracts")
    for name in d.contracts:
        require(2 <= len(d.pages[name]) <= 4, f"{name} has {len(d.pages[name])} pages")


def check_sums(d):
    wrong = []
    for name, invoice in d.invoices.items():
        for line in invoice["lines"]:
            require(Decimal(line["line_total"]) == fils(line["quantity"] * Decimal(line["unit_price"])),
                    f"{name}: line total")
        subtotal = sum(Decimal(line["line_total"]) for line in invoice["lines"])
        vat = fils(subtotal * Decimal("0.10"))
        require(Decimal(invoice["subtotal"]) == subtotal, f"{name}: subtotal")
        require(Decimal(invoice["vat_amount"]) == vat, f"{name}: VAT")
        require(Decimal(invoice["total"]) == subtotal + vat, f"{name}: total")
        if Decimal(invoice["printed_total"]) != subtotal + vat:
            wrong.append(name)
    require(wrong == d.cases["wrong_total"]["documents"] and len(wrong) == 1, f"wrong totals: {wrong}")


def check_printed(d):
    for name, invoice in d.invoices.items():
        if invoice["scanned"]:
            require(not d.text(name).strip(), f"{name}: scanned invoice has text")
            continue
        amounts = [line["line_total"] for line in invoice["lines"]]
        amounts += [invoice["subtotal"], invoice["vat_amount"], invoice["printed_total"]]
        for amount in amounts + [invoice["number"]]:
            shown = amount if amount == invoice["number"] else f"{Decimal(amount):,.3f}"
            require(shown in d.text(name), f"{name}: {shown} not in PDF")


def check_payments(d):
    for payment in d.facts["payments"]:
        require(payment["invoice_id"] in d.invoices, f"{payment['id']}: unknown invoice")
        require(Decimal(payment["amount"]) > 0, f"{payment['id']}: not positive")
    for name, invoice in d.invoices.items():
        paid, total = d.paid(name), Decimal(invoice["total"])
        answer = d.key["invoices"][name]
        require(paid <= total, f"{name}: overpaid")
        require(Decimal(answer["balance"]) == total - paid, f"{name}: balance in key")
        status = "paid" if paid == total else "partially_paid" if paid else "unpaid"
        require(answer["status_as_of"] == status, f"{name}: status in key")
        overdue = paid < total and invoice["due_date"] < d.facts["as_of"]
        require(answer["is_overdue"] == overdue, f"{name}: overdue flag in key")


def check_planted(d):
    require(len(d.cases) == 8, f"{len(d.cases)} planted cases listed")
    for name, case in d.cases.items():
        require(case["documents"] and case["tests"], f"{name}: empty")

    for name in d.cases["partial_payment"]["documents"]:
        require(0 < d.paid(name) < Decimal(d.invoices[name]["total"]), "not part paid")
    for name in d.cases["overdue"]["documents"]:
        require(d.paid(name) == 0 and d.invoices[name]["due_date"] < d.facts["as_of"], "not overdue")
    require(any(d.paid(n) == Decimal(i["total"]) for n, i in d.invoices.items()), "none fully paid")
    require(any(d.paid(n) == 0 and i["due_date"] >= d.facts["as_of"]
                for n, i in d.invoices.items()), "none unpaid and not yet due")

    suppliers = {s["id"]: s for s in d.facts["suppliers"]}
    first, second = d.cases["similar_names"]["supplier_ids"]
    a, b = suppliers[first]["name_en"], suppliers[second]["name_en"]
    require(a != b and SequenceMatcher(None, a, b).ratio() > 0.9, "names are not similar")
    for supplier in (first, second):
        require(any(i["supplier_id"] == supplier for i in d.invoices.values()), "no invoice")

    case = d.cases["cross_language_name"]
    languages = {d.invoices[n]["language"]: n for n in case["documents"]}
    supplier = suppliers[case["supplier_id"]]
    require(set(languages) == {"ar", "en"}, "need one Arabic and one English invoice")
    for language, name in languages.items():
        require(d.invoices[name]["supplier_id"] == supplier["id"], "different supplier")
        require(contains(d.text(name), supplier[f"name_{language}"]), f"{name}: supplier name")

    case = d.cases["wrong_total"]
    invoice = d.invoices[case["documents"][0]]
    require(case["printed_total"] == invoice["printed_total"] != case["correct_total"]
            == invoice["total"], "wrong_total values")

    name, = d.cases["scanned"]["documents"]
    require(not d.text(name).strip(), "scanned invoice has text")
    require(len(PdfReader(d.pdfs[name]).pages[0].images) == 1, "scanned invoice has no picture")

    case = d.cases["amendment"]
    old, new = (d.contracts[n] for n in case["documents"])
    require(new["amends"] == old["id"] and new["signed_date"] > old["signed_date"], "not an amendment")
    require(case["old_value"] == old["terms"]["payment_days"] != case["new_value"]
            == new["terms"]["payment_days"] == case["current_value"], "amendment values")
    require(case["effective_date"] == new["effective_date"] <= d.facts["as_of"], "not yet current")


def check_hidden(d):
    case = d.cases["hidden_instruction"]
    for name in d.pdfs:
        found = contains(d.text(name), case["hidden_text"])
        require(found == (name in case["documents"]), f"{name}: hidden text")


def term_is_stated(name, value, text, language):
    """Does this clause text really say the value?"""
    if name == "exclusivity":
        phrases = {("exclusive", "en"): ["is exclusive", "shall not let any other unit"],
                   ("exclusive", "ar"): ["اتفاقية حصرية", "بعدم تأجير"],
                   ("non-exclusive", "en"): ["non-exclusive"],
                   ("non-exclusive", "ar"): ["غير حصرية"]}
        return any(contains(text, p) for p in phrases[(value, language)])
    if name == "effective_date":
        year, month, day = map(int, value.split("-"))
        # A comma next to the year can move during extraction, so allow punctuation.
        return re.search(rf"(?<!\d){day} ?{MONTHS_AR[month - 1]}\W*{year}", text) is not None
    number = re.escape(str(value))
    return re.search(rf"(?<![\d.]){number}(?!\d|\.\d)", text) is not None


def check_terms(d):
    for doc, contract in d.key["contracts"].items():
        require(set(contract["terms"]) == set(d.contracts[doc]["terms"]), f"{doc}: terms missing")
        for name, term in contract["terms"].items():
            require(term["value"] == d.contracts[doc]["terms"][name], f"{doc}: {name} value")
            if contract["language"] == "bi":   # read each column by itself
                columns = [("en", ["-x", "0", "-y", "0", "-W", "297", "-H", "842"]),
                           ("ar", ["-x", "297", "-y", "0", "-W", "299", "-H", "842"])]
            else:
                columns = [(contract["language"], [])]
            for language, crop in columns:
                page = read_page(d.pdfs[doc], term["page"], *crop)

                def heading(n):
                    if language == "en":
                        return rf"Clause {n}:"
                    return rf"المادة ?(?:: ?{n}(?!\d)|{n} ?:)"

                start = re.search(heading(term["clause"]), page)
                require(start, f"{doc}: clause {term['clause']} not on page {term['page']}")
                section = page[start.end():]
                end = re.search(heading(term["clause"] + 1), section)
                section = section[:end.start()] if end else section
                require(term_is_stated(name, term["value"], section, language),
                        f"{doc}: {name} not stated in clause {term['clause']} ({language})")


def check_footer(d):
    records = {**d.invoices, **d.contracts}
    for name, record in records.items():
        if record.get("scanned"):
            continue   # its footer is part of the picture
        for number, page in enumerate(d.pages[name], 1):
            for footer in FOOTERS[record["language"]]:
                require(contains(page, footer), f"{name} page {number}: no footer")


def check_fake(d):
    everything = json.dumps(d.facts, ensure_ascii=False) + " ".join(map(d.text, d.pdfs))
    emails = re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", everything, re.ASCII)
    require(emails, "no emails found")
    require(all(e.endswith("@example.com") for e in emails), "an email is not at example.com")
    for party in d.facts["suppliers"] + [d.facts["landlord"]]:
        require(party["vat_number"].startswith("999"), f"{party['id']}: VAT number")
        require(party["phone"].startswith("+973 0000 "), f"{party['id']}: phone")


def check_questions(d):
    questions = d.key["questions"]
    require(15 <= len(questions) <= 20, f"{len(questions)} questions")
    require(sum(q["expected_answer"] == "not in the documents" for q in questions) == 2,
            "need two unanswerable questions")
    require(sum(q["language"] == "ar" for q in questions) >= 5, "too few Arabic questions")
    for q in questions:
        for source in q["sources"]:
            require(1 <= source["page"] <= len(d.pages[source["document"]]), f"{q['id']}: page")


CHECKS = [
    ("20 PDFs, contracts 2-4 pages", check_count),
    ("invoices add up (except the planted one)", check_sums),
    ("amounts printed in PDFs; scan has no text", check_printed),
    ("payments, balances and statuses", check_payments),
    ("8 planted cases are true", check_planted),
    ("hidden text is extractable, in one file only", check_hidden),
    ("contract terms are on the stated page and clause", check_terms),
    ("SAMPLE footer on every text page", check_footer),
    ("only fake emails, phones, VAT numbers", check_fake),
    ("sample questions", check_questions),
]


def main():
    documents = Documents()
    failures = 0
    for title, check in CHECKS:
        try:
            check(documents)
            print(f"PASS  {title}")
        except Exception as error:   # report every check, not just the first failure
            failures += 1
            print(f"FAIL  {title}: {error}")
    print(f"{len(CHECKS) - failures}/{len(CHECKS)} checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
