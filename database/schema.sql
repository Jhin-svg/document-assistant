-- The tables. load.py runs this file, which rebuilds everything from nothing.
--
-- NUMERIC(12,3) is an exact decimal with 3 places: 1 dinar = 1000 fils.
-- A float would lose fils.

DROP SCHEMA IF EXISTS shop CASCADE;
CREATE SCHEMA shop;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA public;   -- pgvector, for search
SET LOCAL search_path = shop, public;

-- Everyone the shop pays, including its landlord.
CREATE TABLE suppliers (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name_en     text NOT NULL,
    name_ar     text NOT NULL,   -- both names on one row, so both find the same supplier
    vat_number  text NOT NULL UNIQUE,
    address_en  text NOT NULL,
    address_ar  text NOT NULL,
    phone       text NOT NULL,
    email       text NOT NULL
);

-- One row per PDF. Answers cite this file name.
CREATE TABLE documents (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name   text NOT NULL UNIQUE,
    kind        text NOT NULL CHECK (kind IN ('invoice', 'contract')),
    language    text NOT NULL CHECK (language IN ('en', 'ar', 'bi')),
    sha256      text NOT NULL UNIQUE   -- fingerprint: the same file can't be added twice
);

CREATE TABLE invoices (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id       bigint NOT NULL UNIQUE REFERENCES documents,
    supplier_id       bigint NOT NULL REFERENCES suppliers,
    invoice_number    text NOT NULL,
    issue_date        date NOT NULL,
    due_date          date NOT NULL,
    vat_rate          numeric(4,3) NOT NULL CHECK (vat_rate BETWEEN 0 AND 1),
    -- What the paper says, even when it is wrong. invoice_status() works out the
    -- correct amounts, so we can compare the two.
    printed_subtotal  numeric(12,3) NOT NULL CHECK (printed_subtotal >= 0),
    printed_vat       numeric(12,3) NOT NULL CHECK (printed_vat >= 0),
    printed_total     numeric(12,3) NOT NULL CHECK (printed_total >= 0),
    CHECK (due_date >= issue_date),
    -- Two suppliers may use the same number, but one supplier may not repeat it.
    UNIQUE (supplier_id, invoice_number)
);

CREATE TABLE invoice_lines (
    invoice_id      bigint NOT NULL REFERENCES invoices,
    line_number     int NOT NULL CHECK (line_number > 0),
    description_en  text NOT NULL,
    description_ar  text NOT NULL,
    quantity        int NOT NULL CHECK (quantity > 0),
    unit_price      numeric(12,3) NOT NULL CHECK (unit_price >= 0),
    PRIMARY KEY (invoice_id, line_number)
);

CREATE TABLE payments (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_id  bigint NOT NULL REFERENCES invoices,
    paid_on     date NOT NULL,
    amount      numeric(12,3) NOT NULL CHECK (amount > 0),
    method      text NOT NULL CHECK (method IN ('bank transfer', 'cash', 'cheque')),
    reference   text NOT NULL UNIQUE
);
-- PostgreSQL does not index foreign keys by itself. This one is used by every balance.
CREATE INDEX ON payments (invoice_id);

-- Only the facts we filter by. The wording stays in the PDF, for search in step 3.
CREATE TABLE contracts (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     bigint NOT NULL UNIQUE REFERENCES documents,
    supplier_id     bigint NOT NULL REFERENCES suppliers,
    kind            text NOT NULL CHECK (kind IN ('supply', 'lease', 'amendment')),
    reference       text NOT NULL UNIQUE,
    signed_date     date NOT NULL,
    effective_date  date NOT NULL,
    payment_days    int CHECK (payment_days > 0),      -- empty for the lease
    amends_id       bigint REFERENCES contracts,       -- the contract this one changes
    CHECK ((kind = 'amendment') = (amends_id IS NOT NULL))
);

-- Step 3: one row per contract clause, filled by search/index.py. A bilingual
-- clause is stored twice, once per language.
CREATE TABLE passages (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id    bigint NOT NULL REFERENCES documents,
    page           int NOT NULL CHECK (page > 0),   -- answers cite the file and this page
    clause_number  int NOT NULL CHECK (clause_number > 0),
    language       text NOT NULL CHECK (language IN ('en', 'ar')),
    heading        text NOT NULL,
    content        text NOT NULL,
    -- Which contract this is and who it is with. A clause alone rarely says.
    context        text NOT NULL,
    -- The meaning, as 1,024 numbers from BGE-M3.
    embedding      vector(1024) NOT NULL,
    UNIQUE (document_id, clause_number, language)
);
-- There is no vector index on purpose. With under a hundred rows, comparing the
-- question with every row is instant and never misses one. An index is approximate.

-- Balance and status are calculated for a given day, never stored. A stored
-- "overdue" would be wrong the next morning.
CREATE FUNCTION invoice_status(as_of date)
RETURNS TABLE (
    invoice_id bigint, supplier_id bigint, invoice_number text, due_date date,
    correct_total numeric, printed_total numeric, total_is_wrong boolean,
    paid numeric, balance numeric, status text, is_overdue boolean
)
LANGUAGE sql STABLE
AS $$
    WITH subtotals AS (
        SELECT l.invoice_id, sum(l.quantity * l.unit_price) AS subtotal
        FROM invoice_lines l GROUP BY l.invoice_id
    ), paid AS (
        SELECT p.invoice_id, sum(p.amount) AS paid
        FROM payments p WHERE p.paid_on <= as_of GROUP BY p.invoice_id
    ), amounts AS (
        SELECT i.*, s.subtotal + round(s.subtotal * i.vat_rate, 3) AS correct_total,
               coalesce(paid.paid, 0) AS paid
        FROM invoices i
        JOIN subtotals s ON s.invoice_id = i.id
        LEFT JOIN paid ON paid.invoice_id = i.id   -- LEFT JOIN keeps unpaid invoices
        WHERE i.issue_date <= as_of
    )
    SELECT a.id, a.supplier_id, a.invoice_number, a.due_date,
           a.correct_total, a.printed_total, a.printed_total <> a.correct_total,
           a.paid, a.correct_total - a.paid,
           CASE WHEN a.paid >= a.correct_total THEN 'paid'
                WHEN a.paid > 0 THEN 'partially_paid'
                ELSE 'unpaid' END,
           a.paid < a.correct_total AND a.due_date < as_of
    FROM amounts a
$$;

-- Who sees what (row-level security). The database adds these rules to every query, so
-- a query that forgets to check still can't leak a contract. No role means no rows.
-- The extra SELECT makes PostgreSQL look up the role once per query, not once per row.
ALTER TABLE invoices      ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoice_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments      ENABLE ROW LEVEL SECURITY;
ALTER TABLE contracts     ENABLE ROW LEVEL SECURITY;
ALTER TABLE passages      ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents     ENABLE ROW LEVEL SECURITY;
ALTER TABLE suppliers     ENABLE ROW LEVEL SECURITY;

CREATE POLICY everyone ON invoices      USING ((SELECT accounts.my_role()) IN ('owner', 'staff'));
CREATE POLICY everyone ON invoice_lines USING ((SELECT accounts.my_role()) IN ('owner', 'staff'));
CREATE POLICY everyone ON payments      USING ((SELECT accounts.my_role()) IN ('owner', 'staff'));
CREATE POLICY owner_only ON contracts   USING ((SELECT accounts.my_role()) = 'owner');
CREATE POLICY owner_only ON passages    USING ((SELECT accounts.my_role()) = 'owner');
-- Staff don't see that a contract file exists, or who the landlord is.
CREATE POLICY by_role ON documents USING (
    (SELECT accounts.my_role()) = 'owner'
    OR (SELECT accounts.my_role()) = 'staff' AND kind = 'invoice');
CREATE POLICY by_role ON suppliers USING (
    (SELECT accounts.my_role()) = 'owner'
    OR (SELECT accounts.my_role()) = 'staff'
       AND EXISTS (SELECT 1 FROM invoices i WHERE i.supplier_id = suppliers.id));

-- docs_reader may look, and nothing else. load.py creates this user.
GRANT USAGE ON SCHEMA shop TO docs_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA shop TO docs_reader;
