"""Measure the search on harder questions, and test if a score can say "no answer".

data/hard_questions.json was written and committed before any of it was run, and the
search was not changed afterwards. Tuning the search on its own test would make the
numbers look better than they are.
"""

import json

from accounts.testing import logged_in_as
from database.connect import ROOT
from search.embed import embed
from search.find import rank

BEST_SCORE = "SELECT 1 - min(embedding <=> %s::vector) FROM passages"  # 1 = same meaning


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def measure():
    """Return hits per group, the misses, and the best scores with and without an answer."""
    hard = load("hard_questions.json")
    easy = [q[language] for q in load("search_questions.json") for language in ("en", "ar")]
    groups, misses, answerable, unanswerable = {}, [], [], []
    with logged_in_as("owner") as connection:
        clause_of = {row[0]: [row[1].removesuffix(".pdf"), row[2]] for row in connection.execute(
            """SELECT p.id, d.file_name, p.clause_number
               FROM passages p JOIN documents d ON d.id = p.document_id""")}

        def best_score(vector):
            return connection.execute(BEST_SCORE, [str(vector)]).fetchone()[0]

        for item, vector in zip(hard, embed([q["question"] for q in hard])):
            if item["right"] is None:
                unanswerable.append(best_score(vector))
                continue
            answerable.append(best_score(vector))
            found = [clause_of[p] for p in rank(connection, item["question"], vector)]
            group = groups.setdefault(item["group"], {"asked": 0, "first": 0, "top3": 0})
            group["asked"] += 1
            group["first"] += found[0] == item["right"]
            group["top3"] += item["right"] in found
            if item["right"] not in found:
                misses.append(item["question"])
        answerable += [best_score(vector) for vector in embed(easy)]
    return {"groups": groups, "misses": misses,
            "answerable": answerable, "unanswerable": unanswerable}


def score_limits(answerable, unanswerable):
    """Two ways to pick a cut-off score, and what each one gets wrong."""
    lowest_real, highest_fake = min(answerable), max(unanswerable)
    return {"caught_if_no_real_question_is_lost": sum(s < lowest_real for s in unanswerable),
            "lost_if_every_fake_is_caught": sum(s <= highest_fake for s in answerable)}
