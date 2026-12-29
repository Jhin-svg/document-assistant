"""Rebuild the tables and fill them from data/facts.json.

Everything happens in one transaction: if any row is refused, nothing changes.
Values are always passed as %s parameters, never pasted into the SQL text. That
is what prevents SQL injection.
"""

import hashlib
import json

from psycopg import sql

from .connect import ROOT, connect, read_env

DATA = ROOT / "data"


def insert(cur, table, **values):
    """Insert one row and return it. Table and column names come from our code only."""
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, values)),
        sql.SQL(", ").join(sql.Placeholder() * len(values)),
    )
    return cur.execute(query, list(values.values())).fetchone()


def create_user(cur, user, password_name):
    """Create a database user with few rights, or reset its password if it exists."""
    exists = cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [user]).fetchone()
    cur.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(
        sql.SQL("ALTER" if exists else "CREATE"), sql.Identifier(user),
        sql.Literal(read_env()[password_name])))


def load_document(cur, item, kind):
    content = (DATA / "pdfs" / item["file"]).read_bytes()
    return insert(cur, "documents", file_name=item["file"], kind=kind,
                  language=item["language"], sha256=hashlib.sha256(content).hexdigest())[0]


def load(cur, facts):
    # Each dictionary turns an id from facts.json into the id the database gave the row.
    suppliers, invoices, contracts = {}, {}, {}

    for s in facts["suppliers"] + [facts["landlord"]]:
        columns = {name: value for name, value in s.items() if name != "id"}
        suppliers[s["id"]] = insert(cur, "suppliers", **columns)[0]

    for i in facts["invoices"]:
        invoices[i["id"]] = insert(
            cur, "invoices", document_id=load_document(cur, i, "invoice"),
            supplier_id=suppliers[i["supplier_id"]], invoice_number=i["number"],
            issue_date=i["issue_date"], due_date=i["due_date"], vat_rate=i["vat_rate"],
            printed_subtotal=i["subtotal"], printed_vat=i["vat_amount"],
            printed_total=i["printed_total"])[0]
        for number, line in enumerate(i["lines"], 1):
            insert(cur, "invoice_lines", invoice_id=invoices[i["id"]], line_number=number,
                   description_en=line["description_en"], description_ar=line["description_ar"],
                   quantity=line["quantity"], unit_price=line["unit_price"])

    for p in facts["payments"]:
        insert(cur, "payments", invoice_id=invoices[p["invoice_id"]], paid_on=p["date"],
               amount=p["amount"], method=p["method"], reference=p["reference"])

    # Contracts are in date order, so an original is always loaded before its amendment.
    for c in facts["contracts"]:
        contracts[c["id"]] = insert(
            cur, "contracts", document_id=load_document(cur, c, "contract"),
            supplier_id=suppliers[c["counterparty_id"]], kind=c["kind"],
            reference=c["reference"], signed_date=c["signed_date"],
            effective_date=c["effective_date"], payment_days=c["terms"].get("payment_days"),
            amends_id=contracts.get(c.get("amends")))[0]


if __name__ == "__main__":
    if "LOGIN_PASSWORD" not in read_env():
        raise SystemExit('.env is incomplete. Run "python -m database.make_env" first.')
    facts = json.loads((DATA / "facts.json").read_text(encoding="utf-8"))
    # Leaving the "with" block commits; an error inside it undoes everything.
    with connect("docs_owner") as connection, connection.cursor() as cur:
        create_user(cur, "docs_reader", "READER_PASSWORD")
        create_user(cur, "docs_login", "LOGIN_PASSWORD")
        cur.execute((ROOT / "accounts" / "schema.sql").read_text(encoding="utf-8"))
        cur.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        load(cur, facts)
    print("Loaded", len(facts["invoices"]), "invoices,", len(facts["payments"]),
          "payments and", len(facts["contracts"]), "contracts")
