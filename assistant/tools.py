"""The functions Claude may ask for. This list is all it can do.

Claude never writes SQL. It names a function and fills in the arguments, and our
code runs it as docs_reader, a user that can only read. The database leaves out what
the person asking may not see, so Claude never receives it. Money is added up here
by the database, because language models make mistakes in arithmetic.
"""

import json
from datetime import date

from search.embed import embed
from search.find import find

TODAY = date(2026, 12, 28)  # the fake data is fixed to this day; use date.today() for live data


class ToolError(Exception):
    """A mistake in the request. Claude gets the message and can try again."""


class Sources:
    """Gives each place in a document a short id, such as S1, for Claude to cite."""

    def __init__(self):
        self.places = {}

    def add(self, file, page, clause=None):
        place = {"file": file, "page": page, "clause": clause}
        for source_id, known in self.places.items():
            if known == place:
                return source_id
        source_id = f"S{len(self.places) + 1}"
        self.places[source_id] = place
        return source_id


def list_suppliers(connection, sources):
    rows = connection.execute("SELECT id, name_en, name_ar FROM suppliers ORDER BY id").fetchall()
    return [{"supplier_id": row[0], "name_en": row[1], "name_ar": row[2]} for row in rows]


INVOICES = """
    SELECT d.file_name, s.invoice_number, p.name_en, i.issue_date, s.due_date, i.printed_vat,
           s.printed_total, s.correct_total, s.paid, s.balance, s.status, s.is_overdue
    FROM invoice_status(%(today)s) s
    JOIN invoices i ON i.id = s.invoice_id
    JOIN documents d ON d.id = i.document_id
    JOIN suppliers p ON p.id = s.supplier_id
    WHERE (%(number)s::text IS NULL OR s.invoice_number = upper(%(number)s))
      AND (%(supplier)s::bigint IS NULL OR s.supplier_id = %(supplier)s)
      AND CASE %(show)s WHEN 'all' THEN true
                        WHEN 'not_fully_paid' THEN s.balance > 0
                        WHEN 'overdue' THEN s.is_overdue
                        WHEN 'wrong_total' THEN s.total_is_wrong END
    ORDER BY s.due_date"""


def find_invoices(connection, sources, invoice_number, supplier_id, show):
    if show not in ("all", "not_fully_paid", "overdue", "wrong_total"):
        raise ToolError(f"Unknown value for show: {show}")
    cursor = connection.execute(INVOICES, {"today": TODAY, "number": invoice_number,
                                           "supplier": supplier_id, "show": show})
    names = [column.name for column in cursor.description]
    invoices = [dict(zip(names, row)) for row in cursor]
    for invoice in invoices:
        # Every invoice here is one page long.
        invoice["source"] = sources.add(invoice.pop("file_name"), page=1)
    return {"currency": "BHD", "invoices": invoices, "count": len(invoices),
            "sum_of_correct_totals": sum(i["correct_total"] for i in invoices),
            "sum_of_balances": sum(i["balance"] for i in invoices)}


CONTRACT = """
    SELECT c.reference, s.name_en, c.effective_date, old.file_name, new.file_name, n.effective_date
    FROM documents d
    JOIN contracts c ON c.document_id = d.id
    JOIN suppliers s ON s.id = c.supplier_id
    LEFT JOIN contracts o ON o.id = c.amends_id
    LEFT JOIN documents old ON old.id = o.document_id
    LEFT JOIN contracts n ON n.amends_id = c.id AND n.effective_date <= %s
    LEFT JOIN documents new ON new.id = n.document_id
    WHERE d.file_name = %s"""

CLOSEST_CLAUSE = """
    SELECT p.page, p.clause_number, p.heading, p.content
    FROM passages p JOIN documents d ON d.id = p.document_id
    WHERE d.file_name = %s ORDER BY p.embedding <=> %s::vector LIMIT 1"""


def search_contracts(connection, sources, question):
    clauses = find(connection, question)
    # An old clause must never arrive alone. If a newer document amends that contract,
    # add the amendment's closest clause, so Claude sees both.
    for clause in list(clauses):
        newer = connection.execute(CONTRACT, [TODAY, clause["file"]]).fetchone()[4]
        if newer and newer not in [c["file"] for c in clauses]:
            row = connection.execute(CLOSEST_CLAUSE, [newer, str(embed([question])[0])]).fetchone()
            clauses.append(dict(zip(("page", "clause", "heading", "text"), row), file=newer))

    if not clauses:
        return {"clauses": [], "note": "This user may not see contracts. Tell them so."}
    results = []
    for clause in clauses:
        reference, party, start, amends, amended_by, amended_from = connection.execute(
            CONTRACT, [TODAY, clause["file"]]).fetchone()
        results.append({
            "source": sources.add(clause["file"], clause["page"], clause["clause"]),
            "contract": reference, "with": party, "in_force_from": start,
            "amends_file": amends, "amended_by_file": amended_by, "amended_from": amended_from,
            "heading": clause["heading"], "text_from_document": clause["text"]})
    return {"clauses": results}


def describe(name, description, **arguments):
    """The description Claude reads. "strict" makes the API enforce the argument types."""
    return {"name": name, "description": description, "strict": True,
            "input_schema": {"type": "object", "properties": arguments,
                             "required": list(arguments), "additionalProperties": False}}


FUNCTIONS = {"list_suppliers": list_suppliers, "find_invoices": find_invoices,
             "search_contracts": search_contracts}

DESCRIPTIONS = [
    describe("list_suppliers",
             "List every supplier and the landlord, with their English and Arabic names. Use it to "
             "get a supplier_id. Some names are nearly the same, so compare them letter by letter."),
    describe("find_invoices",
             "Find invoices, with dates, VAT, totals, payments, balance and status, plus sums over "
             "all invoices found. correct_total is recalculated from the invoice lines, and "
             "printed_total is what the paper says.",
             invoice_number={"type": ["string", "null"], "description": "Such as GQ-2026-0156"},
             supplier_id={"type": ["integer", "null"], "description": "From list_suppliers"},
             show={"type": "string", "enum": ["all", "not_fully_paid", "overdue", "wrong_total"]}),
    describe("search_contracts",
             "Search the wording of the contracts: prices, notice, penalties, rent, payment terms. "
             "Name the supplier in the question if you know it. If a clause has amended_by_file, "
             "check whether the amendment changes the answer.",
             question={"type": "string", "description": "A full question, in English or Arabic"}),
]


def run_tool(connection, sources, name, arguments):
    """Run one function from the list and return its result as text."""
    if name not in FUNCTIONS:
        raise ToolError(f"There is no function called {name}")
    expected = next(d for d in DESCRIPTIONS if d["name"] == name)["input_schema"]["required"]
    if set(arguments) != set(expected):
        raise ToolError(f"{name} needs exactly these arguments: {expected}")
    result = FUNCTIONS[name](connection, sources, **arguments)
    return json.dumps(result, ensure_ascii=False, default=str)  # str keeps every fils exact
