"""Command-line indexer and live Chroma smoke test.

From the backend folder: .venv\\Scripts\\python.exe -m app.rag.cli --smoke
"""
import argparse
import json
import sys

from .core import RagService


def main() -> int:
    parser = argparse.ArgumentParser(description="Index fictional policy documents into persistent local Chroma")
    parser.add_argument("--force", action="store_true", help="Re-embed every source")
    parser.add_argument("--smoke", action="store_true", help="Test actual semantic retrieval and citation output")
    args = parser.parse_args()
    service = RagService()
    print("Indexing fictional Northbridge policies (not official regulations)...")
    try:
        info = service.index(force=args.force)
        print(json.dumps(info, indent=2))
        if args.smoke:
            for question in (
                "What prerequisite does Algorithms CS302 require?",
                "What is the maximum credit limit per semester?",
                "How can a Data Structures failure delay the final year project?",
            ):
                result = service.search(question)
                print("\nQUESTION:", question)
                for hit in result["results"][:2]:
                    print(f"  {hit['citation']} {hit['title']} [{hit['section']}] lines {hit['start_line']}-{hit['end_line']} (distance={hit['distance']})")
                if not result["results"]:
                    raise RuntimeError(f"No relevant vector results for sample: {question}")
            print("\n[PASS] Live Chroma model, persistent index and source search worked.")
    except Exception as exc:
        print(f"\n[FAIL] {type(exc).__name__}: {exc}", file=sys.stderr)
        print("Check dependencies, first-use ONNX model download, available disk space, and network.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
