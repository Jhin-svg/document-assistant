"""Run every free check, measure the search, and write docs/results.md.

    python -m evaluation

Needs the database and Ollama running, and database.load and search.index done.
"""

import subprocess
import sys

from database.connect import ROOT

from .search_quality import measure, score_limits

CHECKS = {"fakedocs.check": "Fake documents and answer key",
          "database.check": "Database, balances and rules",
          "search.check": "Reading the PDFs, and the 20 simple questions",
          "assistant.check": "Answer step, with scripted replies",
          "accounts.check": "Login and roles",
          "web.check": "Web pages"}
TARGET = 0.85  # hard questions with the right clause in the top 3. Lower means something broke.


def run_check(module):
    """Run one check as its own program and return its output and whether it passed."""
    done = subprocess.run([sys.executable, "-m", module], cwd=ROOT, capture_output=True, text=True)
    return done.stdout + done.stderr, done.returncode == 0


def percent(part, whole):
    return f"{part / whole:.0%}"


def write_page(passed, quality):
    groups = quality["groups"]
    total = {key: sum(g[key] for g in groups.values()) for key in ("asked", "first", "top3")}
    limits = score_limits(quality["answerable"], quality["unanswerable"])
    real, fake = len(quality["answerable"]), len(quality["unanswerable"])
    lines = [
        "# Results", "",
        "Written by `python -m evaluation`. Don't edit it by hand.", "",
        "## Checks", "", "| Check | Result |", "|---|---|",
        *(f"| {CHECKS[module]} (`{module}`) | {'pass' if ok else 'FAIL'} |"
          for module, ok in passed.items()), "",
        "## Search on harder questions", "",
        "Written before seeing any result, and the search was never tuned on them. The PDF reader "
        "had one later fix, for misplaced commas and split Arabic words. It moved one question "
        "from first place to a lower one.", "",
        "| Questions | Asked | Right clause first | In the top 3 |", "|---|---|---|---|",
        *(f"| {name} | {g['asked']} | {percent(g['first'], g['asked'])} "
          f"| {percent(g['top3'], g['asked'])} |" for name, g in groups.items()),
        f"| **All** | {total['asked']} | {percent(total['first'], total['asked'])} "
        f"| {percent(total['top3'], total['asked'])} |", "",
        "Not found in the top 3:", "", *(f"- {question}" for question in quality["misses"]), "",
        "With 6 questions per group, one question is 17 points. Read the groups as hints.", "",
        '## Can the similarity score say "no answer"?', "",
        f"We compared {real} questions that have an answer with {fake} that don't.", "",
        f"- A cut-off that keeps every real question catches only "
        f"{limits['caught_if_no_real_question_is_lost']} of the {fake} without an answer.",
        f"- A cut-off that catches all {fake} throws away "
        f"{limits['lost_if_every_fake_is_caught']} of the {real} real questions.", "",
        "So the search uses no cut-off. Deciding that the answer isn't there needs something "
        "that reads the clauses.", "",
        "## Written answers", "",
        "This command doesn't test the real Claude model, because that needs an API key and costs "
        "money. [Written answers from the real model](live-answers.md) has the last run.", ""]
    page = ROOT / "docs" / "results.md"
    page.parent.mkdir(exist_ok=True)
    page.write_text("\n".join(lines), encoding="utf-8")
    return total["top3"] / total["asked"]


def main():
    passed = {}
    for module in CHECKS:
        output, passed[module] = run_check(module)
        print(f"{'PASS' if passed[module] else 'FAIL'}  {CHECKS[module]}")
        if not passed[module]:
            print(output)
    hit_rate = write_page(passed, measure())
    good = hit_rate >= TARGET
    print(f"{'PASS' if good else 'FAIL'}  Harder questions: right clause in the top 3 for "
          f"{hit_rate:.0%} (target {TARGET:.0%})\n\nWrote docs/results.md")
    sys.exit(0 if good and all(passed.values()) else 1)


if __name__ == "__main__":
    main()
