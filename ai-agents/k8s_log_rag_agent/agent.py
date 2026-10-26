import argparse
import sys

from .graph import app

DEMO_QUERY = "our container just won't come up and kubectl shows it's failing to grab its image"
OFF_TOPIC_DEMO_QUERY = "why does my sourdough starter smell like nail polish remover"


def ask(query: str) -> str:
    """Run the retrieve -> generate graph over a described issue and return the answer."""
    result = app.invoke({"query": query, "retrieved": [], "answer": ""})
    return result["answer"]


def print_answer(query: str) -> None:
    print(f"=== Issue: {query} ===")
    print(ask(query))
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ask about a Kubernetes/infra issue.")
    parser.add_argument("query", nargs="?", help="Describe the issue you're seeing.")
    parser.add_argument(
        "--demo", action="store_true", help="Run both an on-topic and an off-topic demo query."
    )
    args = parser.parse_args()

    if args.demo or not args.query:
        print("=== Demo: on-topic query - should hit a runbook ===")
        print_answer(DEMO_QUERY)
        print("=== Demo: off-topic query - should hit the no-match fallback ===")
        print_answer(OFF_TOPIC_DEMO_QUERY)
    else:
        print_answer(args.query)

    sys.exit(0)
