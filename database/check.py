"""Test the database against the answer key, logged in as an owner."""

import json
import sys
from decimal import Decimal

import psycopg

from accounts.testing import logged_in_as

from .connect import ROOT, connect

KEY = json.loads((ROOT / "data" / "answer_key.json").read_text(encoding="utf-8"))
AS_OF = KEY["as_of"]


def check_invoices(reader):
    """Totals, payments, balance and status of every invoice match the key."""
    rows = reader.execute(
        """SELECT d.file_name, s.correct_total, s.printed_total, s.paid, s.balance,
                  s.status, s.is_overdue, s.total_is_wrong
           FROM invoice_status(%s) s
           JOIN invoices i ON i.id = s.invoice_id
           JOIN documents d ON d.id = i.document_id""", [AS_OF]).fetchall()
    found = {row[0].removesuffix(".pdf"): row[1:] for row in rows}
    expected = {
        name: (Decimal(i["correct_total"]), Decimal(i["printed_total"]), Decimal(i["paid"]),
               Decimal(i["balance"]), i["status_as_of"], i["is_overdue"],
               i["correct_total"] != i["printed_total"])
        for name, i in KEY["invoices"].items()}
    assert found == expected


def check_questions(reader):
    """Sample questions that need several invoices give the expected answers."""
    answers = {q["id"]: q["expected_answer"] for q in KEY["questions"]}

    overdue = reader.execute(
        "SELECT invoice_number, balance FROM invoice_status(%s) WHERE is_overdue ORDER BY due_date",
        [AS_OF]).fetchall()
    assert ", ".join(number for number, _ in overdue) == answers["q03"]
    assert f"BHD {sum(balance for _, balance in overdue)}" == answers["q05"]

    # The supplier is found by its Arabic name in one question, its English name in the other.
    for question, name in (("q12", "شركة الصقر المخملي للتغليف"), ("q13", "Pomegranate Star Trading")):
        total, = reader.execute(
            """SELECT sum(s.correct_total) FROM invoice_status(%s) s
               JOIN suppliers p ON p.id = s.supplier_id
               WHERE %s IN (p.name_en, p.name_ar)""", [AS_OF, name]).fetchone()
        assert f"BHD {total}" == answers[question], question


def check_amendment(reader):
    """The payment term depends on the day you ask about."""
    for day, expected in (("2026-09-30", 30), ("2026-10-01", 45)):
        days, = reader.execute(
            """SELECT c.payment_days FROM contracts c JOIN suppliers s ON s.id = c.supplier_id
               WHERE s.name_en = 'Oudwhistle Oils Co.' AND c.effective_date <= %s
               ORDER BY c.effective_date DESC LIMIT 1""", [day]).fetchone()
        assert days == expected, day


def refused(connection, statement, error):
    """True if the database refuses a statement for the reason we expect."""
    try:
        with connection.transaction(force_rollback=True):  # never keep the change
            connection.execute(statement)
    except error:
        return True
    return False


def check_reader_cannot_write(reader):
    """The assistant's user can't change data, and has no special powers."""
    denied = psycopg.errors.InsufficientPrivilege
    for statement in ("DELETE FROM payments", "UPDATE invoices SET printed_total = 0",
                      "INSERT INTO payments (invoice_id, paid_on, amount, method, reference) "
                      "VALUES (1, '2026-12-28', 1, 'cash', 'x')",
                      "DROP TABLE payments", "CREATE TABLE shop.extra (id int)",
                      "CREATE TABLE public.extra (id int)"):
        assert refused(reader, statement, denied), statement
    powers = reader.execute(
        """SELECT rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb
           FROM pg_roles WHERE rolname = current_user""").fetchone()
    assert powers == (False,)


def check_bad_data_refused(owner):
    """The constraints hold even for the owner."""
    errors = psycopg.errors
    payment = "INSERT INTO payments (invoice_id, paid_on, amount, method, reference) VALUES "
    copy = ("INSERT INTO invoices (document_id, supplier_id, invoice_number, issue_date, due_date, "
            "vat_rate, printed_subtotal, printed_vat, printed_total) SELECT (SELECT id FROM documents "
            "WHERE kind = 'contract' LIMIT 1), {}, invoice_number, issue_date, due_date, vat_rate, "
            "printed_subtotal, printed_vat, printed_total FROM invoices WHERE id = 1")
    for statement, error in (
            (payment + "(1, '2026-12-28', -5, 'cash', 'x')", errors.CheckViolation),
            (payment + "(9999, '2026-12-28', 5, 'cash', 'x')", errors.ForeignKeyViolation),
            (copy.format("NULL"), errors.NotNullViolation),         # no supplier
            (copy.format("supplier_id"), errors.UniqueViolation),   # number used twice
            ("UPDATE invoices SET due_date = issue_date - 1", errors.CheckViolation)):
        assert refused(owner, statement, error), statement


if __name__ == "__main__":
    failed = 0
    with logged_in_as("owner") as reader, connect("docs_owner") as owner:
        reader.autocommit = owner.autocommit = True
        for check, connection in (
                (check_invoices, reader), (check_questions, reader), (check_amendment, reader),
                (check_reader_cannot_write, reader), (check_bad_data_refused, owner)):
            try:
                check(connection)
                print("PASS ", check.__doc__)
            except AssertionError as error:
                failed += 1
                print("FAIL ", check.__doc__, error)
    sys.exit(1 if failed else 0)
