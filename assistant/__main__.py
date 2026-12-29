"""Ask a question: python -m assistant "Which invoices are overdue?" """

import sys

import anthropic

from accounts.sessions import connect_logged_in
from search.find import find

from .answer import NoAnswer, answer, make_client


def place(source):
    clause = f", clause {source['clause']}" if source["clause"] else ""
    return f"{source['file']}, page {source['page']}{clause}"


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python -m assistant "your question"')
    question, client = sys.argv[1], make_client()
    with connect_logged_in() as connection:
        if client is None:
            print("No ANTHROPIC_API_KEY in .env, so here are the closest contract clauses.")
            clauses = find(connection, question)
            if not clauses:
                print("There are none that you may see.")
            for clause in clauses:
                print(f"\n{place(clause)}: {clause['heading']}\n   {clause['text']}")
            return
        try:
            reply = answer(client, connection, question)
        except NoAnswer as reason:
            raise SystemExit(f"No answer shown. {reason}")
        except anthropic.AuthenticationError:
            raise SystemExit("The API key in .env was refused.")
        except anthropic.APIStatusError as error:
            raise SystemExit(f"The Claude API returned an error: {error.message}")
        except anthropic.APIConnectionError:
            raise SystemExit("Could not reach the Claude API. Check your internet connection.")
    print(reply["text"])
    for source in reply["sources"]:
        print("  Source:", place(source))


if __name__ == "__main__":
    main()
