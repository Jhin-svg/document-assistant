"""Test the reading and measure the search against the answer key.

data/search_questions.json asks each question in English and in Arabic. The
answer key says which clause holds the answer. We count how often that clause is
in the top 3 results, which is called "hit rate at 3".
"""

import json
import sys

from accounts.testing import logged_in_as
from database.connect import ROOT

from .embed import embed
from .find import rank

CLAUSES = {"contract-01": 26, "contract-02": 14, "contract-03": 14,  # 26: 13 in two languages
           "contract-04": 14, "contract-05": 10}
TARGET = 0.9


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def check_reading(rows, key):
    """Every clause was found, on the page the answer key gives."""
    pages = {}
    for _, contract, page, clause in rows:
        pages.setdefault(contract, []).append((clause, page))
    assert {name: len(found) for name, found in pages.items()} == CLAUSES
    for name, contract in key["contracts"].items():
        for term, place in contract["terms"].items():
            assert (place["clause"], place["page"]) in pages[name], (name, term)


def main():
    key, questions = load("answer_key.json"), load("search_questions.json")
    with logged_in_as("owner") as connection:
        rows = connection.execute(
            """SELECT p.id, replace(d.file_name, '.pdf', ''), p.page, p.clause_number
               FROM passages p JOIN documents d ON d.id = p.document_id""").fetchall()
        check_reading(rows, key)
        print("PASS ", check_reading.__doc__)

        clause_of = {passage_id: (contract, clause) for passage_id, contract, _, clause in rows}
        tests = {"English questions": [], "Arabic questions": [], "Contract numbers": []}
        for q in questions:
            place = key["contracts"][q["contract"]]["terms"][q["term"]]
            tests["English questions"].append((q["en"], (q["contract"], place["clause"])))
            tests["Arabic questions"].append((q["ar"], (q["contract"], place["clause"])))
        for contract in load("facts.json")["contracts"]:  # clause 1 states the number
            tests["Contract numbers"].append(
                (f"Which contract is {contract['reference']}?", (contract["id"], 1)))

        ok = True
        print(f"\n{'':<20}{'asked':>6}{'first':>8}{'top 3':>8}")
        for name, items in tests.items():
            first = top3 = 0
            for (question, right), vector in zip(items, embed([q for q, _ in items])):
                found = [clause_of[p] for p in rank(connection, question, vector)]
                first += found[0] == right
                top3 += right in found
                if right not in found:
                    print("missed:", question, "->", found)
            print(f"{name:<20}{len(items):>6}{first / len(items):>8.0%}{top3 / len(items):>8.0%}")
            ok = ok and top3 / len(items) >= TARGET
    print("\nPASS " if ok else "\nFAIL ",
          f"The right clause is in the top 3 at least {TARGET:.0%} of the time.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
