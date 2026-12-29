"""Try it: python -m search "Can the glass supplier raise its prices?" """

import sys

from database.connect import connect

from .find import find

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m search "your question"')
    with connect("docs_reader") as connection:
        for number, clause in enumerate(find(connection, sys.argv[1]), 1):
            print(f"\n{number}. {clause['file']}, page {clause['page']}, "
                  f"clause {clause['clause']}: {clause['heading']}\n   {clause['text']}")
