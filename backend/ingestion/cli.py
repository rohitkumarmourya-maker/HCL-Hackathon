"""Try the ingestion from the terminal:

    python -m ingestion ingest demo --github https://github.com/pallets/itsdangerous
    python -m ingestion ingest demo --zip repo.zip
    python -m ingestion search demo "how are tokens signed?" --segment code
"""

import argparse
import json

from . import Segment, VectorStore, ingest_repository


def main():
    parser = argparse.ArgumentParser(prog="python -m ingestion")
    commands = parser.add_subparsers(dest="command", required=True)

    ingest = commands.add_parser("ingest")
    ingest.add_argument("repo_id")
    ingest.add_argument("--github")
    ingest.add_argument("--zip")
    ingest.add_argument("--dir")

    search = commands.add_parser("search")
    search.add_argument("repo_id")
    search.add_argument("query")
    search.add_argument("--segment", choices=[s.value for s in Segment])
    search.add_argument("-k", type=int, default=5)

    args = parser.parse_args()
    if args.command == "ingest":
        report = ingest_repository(args.repo_id, github_url=args.github, zip_path=args.zip, local_dir=args.dir)
        print(json.dumps(report, indent=2))
    else:
        segments = [Segment(args.segment)] if args.segment else None
        for hit in VectorStore(args.repo_id).search(args.query, segments, args.k):
            label = hit["metadata"]["symbol"] or hit["metadata"]["heading"]
            print(f"[{hit['score']:.3f}] {hit['location']}  {label}")


if __name__ == "__main__":
    main()
