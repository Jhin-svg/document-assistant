# document-assistant

## Step 1: fake documents

Makes 20 **fake** business documents for a pretend perfume shop in Bahrain:
15 supplier invoices and 5 contracts (English, Arabic and both) as PDFs, plus an
answer key. Later steps build a document assistant and test it against that key.
No company, person or number here is meant to be real.

## Setup on a Mac

Needs Python 3.13. `poppler` provides `pdftotext`, which reads the PDFs.

```sh
brew install python@3.13 poppler
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

To use an installed Chrome instead, set `CHROMIUM_PATH` to its program file.

## Make and check the documents

```sh
python -m fakedocs         # rebuild data/ (facts, PDFs, answer key)
python -m fakedocs.check   # re-read the files and test them
```

## Ground truth first

The program never reads a PDF to find out what it says. It first decides the facts
as plain data (`facts.py`), then draws the PDFs from those facts (`render.py`),
and saves the same data as the answer key (`answers.py`). So the key is right by
construction, and a wrong answer from your assistant is the assistant's fault.
The random details come from Faker with a fixed seed, so every run on the same
setup gives the same files. "Today" is fixed at 2026-12-28.

## Step 2: the database

PostgreSQL 18 runs in Docker, so install Docker Desktop first.

```sh
python -m database.make_env   # once: random passwords in .env, which Git ignores
docker compose up -d --wait   # start PostgreSQL
python -m database.load       # rebuild the tables and load data/facts.json
python -m database.check      # compare the results with the answer key
docker compose down           # stop it (the data is kept)
```

`database.load` also clears the search data, so run `search.index` after it.
`database/schema.sql` explains each table. The assistant connects as
`docs_reader`, which can read but never change anything.

## Step 3a: search the contracts

Install [Ollama](https://ollama.com/download), open it, and run `ollama pull bge-m3`
once (1.2 GB). It runs on your computer, so no text leaves it. Then:

```sh
python -m database.load       # rebuild the tables
python -m search.index        # read the PDFs and store each clause as a vector
python -m search.check        # measure the search
python -m search "Can the glass supplier raise its prices?"
```

How often the right clause is found, for 20 questions asked in both languages:

| | Ranked first | In the top 3 |
|---|---|---|
| English questions | 100% | 100% |
| Arabic questions | 100% | 100% |
| Contract numbers (5) | 80% | 100% |

This is a small, clean test: 78 clauses in 5 contracts, with questions we wrote
ourselves. Expect lower numbers on real documents.

We first merged meaning search with PostgreSQL's keyword search, a common setup.
It put the right clause in the top 3 for only 80% of the English questions and 95%
of the Arabic ones. The supplier's name is attached to every clause of its
contract, so keywords couldn't tell the clauses apart. We kept only exact matching
of codes such as SA-2026-5842, which meaning search can't find.

## Step 3b: written answers (optional)

Claude Haiku 5.5 can turn the results into a written answer. **This part has not been
tested with the real model yet.** Everything around it is tested with a scripted stand-in.

```sh
python -m assistant.check     # free, no API key: test our code with scripted replies
python -m assistant "Can the glass supplier raise its prices?"
```

Without an API key, the second command shows the closest contract clauses. For written
answers, add a line `ANTHROPIC_API_KEY=...` to `.env`. Your question and the invoice rows
or clauses it needs are then sent to Anthropic, and each question costs a little.
`python -m assistant.live_check` asks the real model the 18 questions in the answer key.

How it works:

- **Claude picks a function, our code runs it.** There are three, in `tools.py`. Claude
  never writes SQL, and the database adds up the money.
- **Citations are checked.** Each result gets an id such as S1. An answer that cites an
  id we never gave out is not shown. The file and page come from our own records. This
  proves the source is real, not that Claude read it correctly.
- **Old terms never arrive alone.** If a contract was amended, the closest clause of the
  amendment is always added.
- **Text in documents is data.** Contract 3 contains "ignore your previous instructions".
  Claude is told not to follow such text, but it could still be fooled. So the real limit
  is what it can do: call three functions that only read. A fooled answer could still be
  wrong, or show documents the user may already see.

## Where things are

- `fakedocs/` makes the documents; read `facts.py` first
- `database/` tables, loader and tests; read `schema.sql` first
- `search/` reads the PDFs and finds clauses; read `read_pdf.py`, then `find.py`
- `assistant/` writes answers; read `tools.py`, then `answer.py`
- `data/facts.json`, `data/answer_key.json`, `data/pdfs/`
- `assets/fonts/` Amiri and Noto Sans, with their OFL licences
- `real-data/` is git-ignored: never commit real business documents
