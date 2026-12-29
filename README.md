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
`docs_reader`, which can read but never change anything, and sees nothing until someone
logs in (step 4). After an update, run `database.make_env` again: it adds what is missing.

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

## Step 4: login and roles

```sh
python -m accounts.add sara owner   # asks for a password, at least 12 characters
python -m accounts.add omar staff
python -m accounts.login            # works for 8 hours on this computer
python -m search "Can the glass supplier raise its prices?"
python -m accounts.logout
python -m accounts.check            # test the login and the roles
```

| | Invoices and payments | Contracts and their clauses |
|---|---|---|
| Owner | yes | yes |
| Staff | yes | no |
| Not logged in | no | no |

- **The database enforces the roles**, with row-level security (see the end of
  `database/schema.sql`). A query that forgets to check the role still can't leak a
  contract. Hidden clauses never reach the search results, so they never reach Claude.
- **The role comes from the login.** A login gives a random token, and PostgreSQL looks up
  the role from it. Our Python code can't simply claim to be the owner.
- **Passwords are stored as Argon2id hashes**, and tokens as SHA-256 hashes.
- **Guessing is slowed down.** After 5 wrong guesses a name has to wait 1 minute, then
  longer, up to 15. The catch: someone who knows your name can make you wait too.

Limits: whoever has the `.env` file has the database's own passwords, so they can read
everything. The roles protect the assistant, not the computer it runs on. The data isn't
encrypted by the app, so turn on FileVault on a Mac.

## Step 5: how good is it?

```sh
python -m evaluation    # run every free check and write docs/results.md
```

The same command runs on GitHub for every push (`.github/workflows/checks.yml`).

The 20 questions in step 3a are clean, so 100% says little. We wrote 24 harder ones, with
typos, two-word questions, Bahraini Arabic and mixed languages, and saved them before
running any. The right clause is in the top 3 for **92%** and first for **79%**.
We didn't tune the search on them afterwards, because that would turn the test into practice.

We also tried to spot questions with no answer from the similarity score. It doesn't work:
a cut-off that catches all 8 of them also throws away 26 of 64 real questions.
[docs/results.md](docs/results.md) has the details.

## Step 6: the web pages

```sh
python -m web          # then open http://127.0.0.1:8000
python -m web.check    # test the pages, mostly by trying to get around them
```

Log in with a user from step 4. **Ask** shows the closest contract clauses, and each source
opens the PDF at the right page. **Invoices** shows totals, balances and what is overdue.

- **The pages hold no access rules.** Each request opens the database with the visitor's
  login, and PostgreSQL returns only what that person may see. That covers the PDFs too:
  for staff, a contract's address gives the same "not found" as a file that doesn't exist.
- **The login cookie** can't be read by scripts or sent by other websites. After a logout,
  a copied cookie is useless.
- **Forms from other websites are refused**, because the browser says where a form came from.
- **Document text is shown as text**, and the pages allow no scripts at all.

It runs on your computer only. A public server would also need HTTPS, a production web
server and the cookie's `secure` setting.

## Where things are

- `fakedocs/` makes the documents; read `facts.py` first
- `database/` tables, loader and tests; read `schema.sql` first
- `search/` reads the PDFs and finds clauses; read `read_pdf.py`, then `find.py`
- `assistant/` writes answers; read `tools.py`, then `answer.py`
- `accounts/` users, login and sessions; read `schema.sql`, then `sessions.py`
- `evaluation/` runs everything and measures the search
- `web/` the pages; read `app.py` first
- `data/facts.json`, `data/answer_key.json`, `data/pdfs/`
- `assets/fonts/` Amiri and Noto Sans, with their OFL licences
- `real-data/` is git-ignored: never commit real business documents
