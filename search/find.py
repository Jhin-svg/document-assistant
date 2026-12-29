"""Find the clauses that best match a question.

Search goes by meaning: it compares vectors, so an Arabic question can find an
English clause. Vectors are bad at one thing, exact codes such as SA-2026-5842,
because a code has no meaning. So clauses containing a code from the question
come first.

We also tried general keyword search, merged with the meaning search. On our
test questions it made the results worse, so it isn't here (see docs/how-it-works.md).
"""

import re

from .embed import embed

BEST_CLAUSES = """
    SELECT id FROM passages
    ORDER BY (SELECT count(*) FROM unnest(%s::text[]) AS code
              WHERE strpos(lower(content), code) > 0) DESC,
             embedding <=> %s::vector   -- cosine distance: smaller means closer
    LIMIT %s"""


def codes_in(question):
    """Words with 5 or more digits: contract, invoice and VAT numbers, but not years."""
    words = re.findall(r"[a-z0-9][a-z0-9.\-]*[a-z0-9]", question.lower())
    return [word for word in words if len(re.findall(r"\d", word)) >= 5]


def rank(connection, question, vector, limit=3):
    """Return the ids of the best clauses, best first."""
    rows = connection.execute(BEST_CLAUSES, [codes_in(question), str(vector), limit])
    return [row[0] for row in rows]


def find(connection, question, limit=3):
    """Return the best clauses as dictionaries, each with its file and page."""
    best = rank(connection, question, embed([question])[0], limit)
    rows = connection.execute(
        """SELECT p.id, d.file_name, p.page, p.clause_number, p.heading, p.content
           FROM passages p JOIN documents d ON d.id = p.document_id WHERE p.id = ANY(%s)""",
        [best]).fetchall()
    names = ("id", "file", "page", "clause", "heading", "text")
    found = {row[0]: dict(zip(names, row)) for row in rows}
    return [found[passage_id] for passage_id in best]
