"""`python -m fakedocs` rebuilds everything: facts, then PDFs, then answer key."""

import json

from . import answers, facts, render
from .config import DATA_DIR


def write_json(name, data):
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    (DATA_DIR / name).write_text(text, encoding="utf-8")


def main():
    data, plans = facts.build()
    render.render_all(data)
    write_json("facts.json", data)
    write_json("answer_key.json", answers.build(data, plans))
    print(f"Wrote {len(data['invoices'])} invoices and {len(data['contracts'])} contracts to {DATA_DIR}")


if __name__ == "__main__":
    main()
