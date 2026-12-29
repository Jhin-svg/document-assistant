"""Ask the real Claude the questions in the answer key. Needs an API key, and costs money.

A question passes if the numbers match, a right document is cited, and Claude says so
when the answer isn't in the documents. Yes-or-no wording still needs a person to read.
"""

import json
import re
import sys

from accounts.testing import logged_in_as
from database.connect import ROOT

from .answer import NoAnswer, answer, make_client


def numbers(text):
    """Every number in a text. int() also turns Arabic digits into ordinary ones."""
    text = "".join(str(int(c)) if c.isdigit() else c for c in text).replace("٫", ".")
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def is_right(question, reply):
    if not question["sources"]:
        return not reply["found"]
    right_files = {source["document"] + ".pdf" for source in question["sources"]}
    cited = {source["file"] for source in reply["sources"]}
    return bool(right_files & cited) and numbers(question["expected_answer"]) <= numbers(reply["text"])


def main():
    client = make_client()
    if client is None:
        raise SystemExit("This check needs ANTHROPIC_API_KEY in .env")
    questions = json.loads((ROOT / "data" / "answer_key.json").read_text(encoding="utf-8"))["questions"]
    passed = 0
    with logged_in_as("owner") as connection:
        for question in questions:
            try:
                reply = answer(client, connection, question["question"])
            except NoAnswer as reason:
                reply = {"text": f"No answer shown. {reason}", "found": None, "sources": []}
            right = is_right(question, reply)
            passed += right
            print(f"\n{'PASS' if right else 'FAIL'}  {question['question']}\n"
                  f"      expected: {question['expected_answer']}\n      answer:   {reply['text']}\n"
                  f"      sources:  {', '.join(s['file'] for s in reply['sources']) or 'none'}")
    print(f"\n{passed} of {len(questions)} passed")
    sys.exit(0 if passed == len(questions) else 1)


if __name__ == "__main__":
    main()
