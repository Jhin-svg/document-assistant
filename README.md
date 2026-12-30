# Document assistant

Ask a question in Arabic or English and get the contract clause that answers it, with the file
and page. It runs on your own computer, and PostgreSQL decides who may see what.

![An Arabic question about payment time finds the amendment that sets it to 45 days, above the old 30-day clause](docs/images/ask.png)

*"How many days do we have to pay Oudwhistle's invoices now?" The amendment comes first (45 days),
and the old 30-day clause carries a warning.*

All 20 documents belong to an invented perfume shop. No company, person or number is meant to be real.

## Results

| Search test | Questions | Right clause first | In the top 3 |
|---|---|---|---|
| Simple, English | 20 | 100% | 100% |
| Simple, Arabic | 20 | 100% | 100% |
| Harder: typos, two words, Bahraini Arabic, mixed languages | 24 | 79% | 92% |

The harder questions were saved before the first run, and the search was not tuned on them. This is
a small test on clean documents (78 clauses in 5 contracts), so expect lower numbers on real ones.
[All results, including what failed](docs/results.md).

**Written answers:** Claude Haiku 5.5 passed 17 of 18 questions in its first run.
[Read all 18 answers](docs/live-answers.md), including the one that failed.

**Every change is tested:** my [evaluation platform](https://github.com/Jhin-svg/eval-platform) asks
these questions again on each pull request. It found three bugs in the written answers, all fixed
since. The latest baseline, with each question asked 5 times, passed 90 of 90.

## What it does

- **Searches by meaning in two languages.** An Arabic question can find an English clause.
- **Shows its source.** Every result opens the PDF at the right page.
- **Notices amendments.** A clause from a contract that was changed later says so.
- **Tracks invoices.** The database works out totals, balances and what is overdue.
- **Has two roles.** The owner sees everything. Staff see invoices but no contracts.
- **Can write answers with Claude Haiku 5.5.** This is optional and needs an API key.

## How it works

```mermaid
flowchart LR
    Q[Question] --> L{Logged in?}
    L -->|owner or staff| DB[(PostgreSQL<br>row-level security)]
    PDF[Contract PDFs] -->|one vector per clause<br>BGE-M3, on this computer| DB
    DB -->|only rows this<br>person may see| R[Clauses with<br>file and page]
    R -.->|optional| H[Claude Haiku<br>written answer]
    H -.-> C[Citations checked<br>by our code]
```

Decisions that shaped it:

- **The database enforces the roles, not the Python code.** A query that forgets to check the role
  still can't leak a contract, and hidden clauses never reach the language model.
- **Money is never left to a language model.** It can only call three functions that read, and
  PostgreSQL does the sums.
- **Text in a document is data, not instructions.** One test contract says "ignore your previous
  instructions". A fooled model could still give a wrong answer, but it can't change anything.
- **Keyword search was tried and dropped.** Added to the meaning search, it lowered the top 3 score
  on the simple English questions from 100% to 80%.

[How each part works](docs/how-it-works.md) has the details and the reasons.

## Limits

- Written answers were tested with the real model on 18 questions, plus one that targets the
  instruction hidden in a contract. It ignored that instruction, but one try is not proof.
- The search always returns its closest clauses, even when none of them has the answer.
- Anyone who has the `.env` file can read the whole database. The app doesn't encrypt the data or
  make backups, so turn on disk encryption (FileVault on a Mac).
- It is made for one computer. A public server would also need HTTPS and a production web server.

## Run it on a Mac

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/),
[Ollama](https://ollama.com/download) and [Homebrew](https://brew.sh). Open Docker Desktop and
Ollama first. The embedding model is a 1.2 GB download.

```sh
git clone https://github.com/Jhin-svg/document-assistant && cd document-assistant
brew install python@3.13 poppler
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ollama pull bge-m3

python -m database.make_env          # random passwords in .env, which Git ignores
docker compose up -d --wait          # start PostgreSQL
python -m database.load              # invoices, contracts and payments
python -m search.index               # read the contracts and store each clause

python -m accounts.add sara owner    # asks you to make up a password
python -m accounts.add omar staff
python -m web                        # then open http://127.0.0.1:8000
```

Stop it with Control-C and `docker compose down`. The data is kept.

`python -m evaluation` runs every check and rewrites the results page. The same command runs on
GitHub after every push. Each pull request is also tested with the real model, and turns red if the
answers got worse.

## Where things are

| Folder | What it does | Read first |
|---|---|---|
| `fakedocs/` | makes the PDFs and the answer key | `facts.py` |
| `database/` | tables, access rules and loader | `schema.sql` |
| `search/` | reads the PDFs and finds clauses | `read_pdf.py` |
| `assistant/` | writes answers and checks citations | `tools.py` |
| `accounts/` | users, passwords and logins | `schema.sql` |
| `web/` | the pages | `app.py` |
| `evaluation/` | runs everything and measures the search | `search_quality.py` |

Built with Python, Flask, PostgreSQL with pgvector, Ollama and Docker. The fonts in `assets/fonts/`
(Amiri and Noto Sans) come with their OFL licences.
