"""Try it: python -m search "Can the glass supplier raise its prices?" """

import sys

from accounts.sessions import connect_logged_in

from .find import find

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m search "your question"')
    with connect_logged_in() as connection:
        clauses = find(connection, sys.argv[1])
        if not clauses:
            print("No contract clauses that you may see.")
        for number, clause in enumerate(clauses, 1):
            print(f"\n{number}. {clause['file']}, page {clause['page']}, "
                  f"clause {clause['clause']}: {clause['heading']}\n   {clause['text']}")
