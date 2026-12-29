-- Users and logins. These live apart from the shop's tables, because load.py
-- rebuilds those from nothing and the users must survive that.

CREATE SCHEMA IF NOT EXISTS accounts;

CREATE TABLE IF NOT EXISTS accounts.users (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username       text NOT NULL UNIQUE CHECK (username ~ '^[a-z0-9_.-]{1,50}$'),
    role           text NOT NULL CHECK (role IN ('owner', 'staff')),
    -- Never the password itself. The check refuses anything that isn't an Argon2 hash.
    password_hash  text NOT NULL CHECK (password_hash LIKE '$argon2id$%')
);

-- One row per login. We store only a hash of the token, so a stolen copy of this
-- table can't be used to log in.
CREATE TABLE IF NOT EXISTS accounts.sessions (
    token_hash  bytea PRIMARY KEY,
    user_id     bigint NOT NULL REFERENCES accounts.users ON DELETE CASCADE,
    expires_at  timestamptz NOT NULL
);

-- Wrong guesses per name. Names that don't exist are counted too, so the waiting
-- time doesn't reveal which names are real.
CREATE TABLE IF NOT EXISTS accounts.login_attempts (
    username      text PRIMARY KEY,
    failures      int NOT NULL DEFAULT 0,
    locked_until  timestamptz NOT NULL DEFAULT '-infinity'
);

-- The role behind the token this connection sent, or NULL if nobody is logged in.
-- SECURITY DEFINER lets docs_reader get this one answer without being able to read
-- the tables above. The role comes from the token, so a connection can't just claim one.
CREATE OR REPLACE FUNCTION accounts.my_role() RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
AS $$
    SELECT u.role FROM accounts.sessions s JOIN accounts.users u ON u.id = s.user_id
    WHERE s.token_hash = sha256(convert_to(current_setting('app.session', true), 'UTF8'))
      AND s.expires_at > now()
$$;
REVOKE ALL ON FUNCTION accounts.my_role() FROM PUBLIC;

-- docs_reader may ask for the role. docs_login checks passwords and sees no documents.
GRANT USAGE ON SCHEMA accounts TO docs_reader, docs_login;
GRANT EXECUTE ON FUNCTION accounts.my_role() TO docs_reader;
GRANT SELECT ON accounts.users TO docs_login;
GRANT SELECT, INSERT, DELETE ON accounts.sessions TO docs_login;
GRANT SELECT, INSERT, UPDATE, DELETE ON accounts.login_attempts TO docs_login;
