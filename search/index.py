"""Read every contract, embed its clauses, and store them in the passages table.

Run it again after database.load, which rebuilds the tables from nothing.
"""

from database.connect import ROOT, connect

from .embed import embed
from .read_pdf import read_clauses

KINDS = {"supply": ("Supply agreement", "اتفاقية توريد"),
         "lease": ("Shop lease", "عقد إيجار محل"),
         "amendment": ("Amendment to supply agreement", "ملحق تعديل اتفاقية توريد")}
BATCH = 8  # clauses sent to the model at once: small, to keep memory use low


def main():
    with connect("docs_owner") as connection, connection.cursor() as cur:
        contracts = cur.execute(
            """SELECT d.id, d.file_name, d.language, c.kind, s.name_en, s.name_ar
               FROM contracts c JOIN documents d ON d.id = c.document_id
               JOIN suppliers s ON s.id = c.supplier_id ORDER BY d.file_name""").fetchall()
        passages = []
        for document_id, file_name, language, kind, name_en, name_ar in contracts:
            context = f"{KINDS[kind][0]}, {name_en}. {KINDS[kind][1]}، {name_ar}."
            for clause in read_clauses(ROOT / "data" / "pdfs" / file_name, language):
                passages.append((document_id, context, clause))

        cur.execute("DELETE FROM passages")
        for start in range(0, len(passages), BATCH):
            batch = passages[start:start + BATCH]
            # The model sees the context too, so "Oudwhistle payment" finds the right contract.
            texts = [f"{context}\n{c['heading']}\n{c['text']}" for _, context, c in batch]
            for (document_id, context, c), vector in zip(batch, embed(texts)):
                cur.execute(
                    """INSERT INTO passages (document_id, page, clause_number, language, heading,
                                             content, context, embedding)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)""",
                    [document_id, c["page"], c["number"], c["language"], c["heading"],
                     c["text"], context, str(vector)])
            print(f"{min(start + BATCH, len(passages))} of {len(passages)} clauses stored")


if __name__ == "__main__":
    main()
