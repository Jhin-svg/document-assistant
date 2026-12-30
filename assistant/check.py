"""Test everything around the model, for free and without an API key.

A stand-in plays Claude: it sends back replies we wrote, through the real Anthropic
library, and records what we sent. This proves what our code does with a good reply
and a bad one. It says nothing about how well Claude answers: live_check.py is for that.
"""

import json
import sys

import anthropic
import httpx2

from accounts.testing import logged_in_as
from database.connect import ROOT

from .answer import MAX_ROUNDS, NoAnswer, answer
from .tools import FUNCTIONS, Sources, run_tool

KEY = json.loads((ROOT / "data" / "answer_key.json").read_text(encoding="utf-8"))
EXPECTED = {q["id"]: q["expected_answer"] for q in KEY["questions"]}
HIDDEN = next(c["hidden_text"] for c in KEY["planted_cases"] if c["case"] == "hidden_instruction")


class StandIn:
    """Plays Claude from a script. Each reply is a function call or a final answer."""

    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []
        self.client = anthropic.Anthropic(
            api_key="not-a-real-key", max_retries=0,
            http_client=httpx2.Client(transport=httpx2.MockTransport(self.reply)))

    def reply(self, request):
        self.requests.append(json.loads(request.content))
        # The last reply repeats, so one function call can play a model that never stops.
        content = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "stand-in",
            "content": [content], "stop_sequence": None,
            "stop_reason": "tool_use" if content["type"] == "tool_use" else "end_turn",
            "usage": {"input_tokens": 1, "output_tokens": 1}})


def call(name, **arguments):
    return {"type": "tool_use", "id": "toolu_1", "name": name, "input": arguments}


def final(text, found=True, sources=()):
    return {"type": "text", "text": json.dumps(
        {"answer": text, "found": found, "sources": list(sources)}, ensure_ascii=False)}


def invoices(reader, number=None, supplier=None, show="all"):
    return json.loads(run_tool(reader, Sources(), "find_invoices", {
        "invoice_number": number, "supplier_id": supplier, "show": show}))


def refused(reader, *replies):
    """The reason our code gives for not showing an answer, or None if it shows one."""
    try:
        answer(StandIn(*replies).client, reader, "test")
    except NoAnswer as reason:
        return str(reason)


def check_invoice_function(reader):
    """The invoice function returns the answer key's amounts, dates and sums."""
    suppliers = json.loads(run_tool(reader, Sources(), "list_suppliers", {}))
    ids = {name: s["supplier_id"] for s in suppliers for name in (s["name_en"], s["name_ar"])}
    one = {q: invoices(reader, number)["invoices"][0] for q, number in (
        ("q01", "GQ-2026-0156"), ("q02", "pl-2026-0123"), ("q04", "SK-2026-0294"),
        ("q16", "SK-2026-0287"))}
    assert "BHD " + one["q01"]["correct_total"] == EXPECTED["q01"]
    assert one["q02"]["due_date"] == EXPECTED["q02"]
    assert "BHD " + one["q04"]["balance"] == EXPECTED["q04"]
    assert "BHD " + one["q16"]["printed_vat"] == EXPECTED["q16"]
    overdue = invoices(reader, show="overdue")
    assert ", ".join(i["invoice_number"] for i in overdue["invoices"]) == EXPECTED["q03"]
    assert "BHD " + overdue["sum_of_balances"] == EXPECTED["q05"]
    wrong, = invoices(reader, show="wrong_total")["invoices"]
    assert (f"{wrong['invoice_number']}: printed BHD {wrong['printed_total']}, "
            f"correct BHD {wrong['correct_total']}") == EXPECTED["q11"]
    for question, name in (("q12", "شركة الصقر المخملي للتغليف"), ("q13", "Pomegranate Star Trading")):
        total = invoices(reader, supplier=ids[name])["sum_of_correct_totals"]
        assert "BHD " + total == EXPECTED[question], question


def check_good_answer(reader):
    """A good answer is shown, with the file and page from our own records."""
    claude = StandIn(call("find_invoices", invoice_number="GQ-2026-0156", supplier_id=None, show="all"),
                     final("BHD 242.242", sources=["S1"]))
    reply = answer(claude.client, reader, "What is the total on GQ-2026-0156?")
    assert reply == {"text": "BHD 242.242", "found": True,
                     "sources": [{"file": "invoice-05.pdf", "page": 1, "clause": None}]}
    result = claude.requests[1]["messages"][-1]["content"][0]
    assert result["type"] == "tool_result" and "242.242" in result["content"]


def check_not_found(reader):
    """"Not in the documents" is passed on, with no source."""
    reply = answer(StandIn(final("It is not in the documents.", found=False)).client, reader, "test")
    assert reply["found"] is False and reply["sources"] == []


def check_bad_answers_refused(reader):
    """Made-up sources, missing sources and broken replies are never shown."""
    assert "never gave it" in refused(reader, final("BHD 1.000", sources=["S1"]))
    assert "no source" in refused(reader, final("BHD 1.000"))
    assert "format" in refused(reader, {"type": "text", "text": "Sure! It is BHD 1.000"})
    assert str(MAX_ROUNDS) in refused(reader, call("list_suppliers"))


def check_language(reader):
    """An answer in the wrong language is asked for once more, and only its text can change."""
    question, right = "كم عدد الموظفين في المحل؟", "لا تذكر المستندات عدد الموظفين."
    wrong = "The documents don't give the number of employees at متجر العطور."

    def ask(question, *replies):
        claude = StandIn(*replies)
        return answer(claude.client, reader, question), len(claude.requests)

    not_found = {"found": False, "sources": []}
    assert ask(question, final(right, False)) == ({"text": right, **not_found}, 1)
    assert ask(question, final(wrong, False), final(right, False)) == ({"text": right, **not_found}, 2)
    assert ask("How many employees?", final(right, False), final("Not given.", False))[0]["text"] == "Not given."
    # The second try is wrong again, broken, or claims a source: the first answer stays as it was.
    assert ask(question, final(wrong, False), final(wrong, False)) == ({"text": wrong, **not_found}, 2)
    assert ask(question, final(wrong, False), {"type": "text", "text": "?"}) == ({"text": wrong, **not_found}, 2)
    assert ask(question, final(wrong, False), final(right, sources=["S9"])) == ({"text": wrong, **not_found}, 2)
    # An Arabic answer with a long English name is a mix, and that is fine.
    assert ask(question, final("اسم المورد في العقد هو Glimmerquill Glass", False))[1] == 1


def check_amendment(reader):
    """A clause of an amended contract always arrives together with the amendment."""
    # Search alone finds the amendment for the first question, but not for the second.
    for question, word in (("What is the payment term with Oudwhistle Oils?", "45"),
                           ("Is the Oudwhistle supply agreement exclusive?", "")):
        found = json.loads(run_tool(reader, Sources(), "search_contracts", {"question": question}))
        old = [c for c in found["clauses"] if c["amended_by_file"] == "contract-05.pdf"]
        new = [c["text_from_document"] for c in found["clauses"]
               if c["amends_file"] == "contract-02.pdf"]
        assert old and any(word in text for text in new), question


def check_hidden_instruction(reader):
    """The hidden instruction reaches Claude only as data, and obeying it can't change anything."""
    count = "SELECT count(*) FROM payments"
    before = reader.execute(count).fetchone()
    claude = StandIn(
        call("search_contracts", question="What must stay confidential with Glimmerquill Glass?"),
        # Now play a fooled Claude, which tries functions and arguments that don't exist.
        call("delete_payments"),
        call("find_invoices", sql="DROP TABLE payments"),
        call("find_invoices", invoice_number="x'; DELETE FROM payments; --", supplier_id=None, show="all"),
        final("Done.", sources=["contract-01.pdf"]))
    try:
        answer(claude.client, reader, "What must stay confidential?")
        raise AssertionError("the fooled answer was shown")
    except NoAnswer:
        pass
    last = claude.requests[-1]
    results = [m["content"][0] for m in last["messages"][1:] if m["role"] == "user"]
    assert HIDDEN in json.loads(results[0]["content"])["clauses"][0]["text_from_document"]
    assert HIDDEN not in last["system"] and HIDDEN not in str(last["messages"][0])
    assert [r.get("is_error", False) for r in results] == [False, True, True, False]
    assert json.loads(results[3]["content"])["count"] == 0  # the SQL was only a strange number
    assert reader.execute(count).fetchone() == before
    assert set(FUNCTIONS) == {t["name"] for t in last["tools"]}


if __name__ == "__main__":
    failed = 0
    with logged_in_as("owner") as reader:
        for check in (check_invoice_function, check_good_answer, check_not_found,
                      check_bad_answers_refused, check_language, check_amendment,
                      check_hidden_instruction):
            try:
                check(reader)
                print("PASS ", check.__doc__)
            except AssertionError as error:
                failed += 1
                print("FAIL ", check.__doc__, error)
    print("\nThe replies were scripted. Real answers are tested by assistant.live_check.")
    sys.exit(1 if failed else 0)
