from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from .io_utils import dedupe_leads, load_leads
from .pipeline import qualify_one
from .report import write_digest, write_lead_card


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="intern011-lead-agent")
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("qualify", help="Qualify leads from JSON/CSV")
    q.add_argument("input_path", help="Path to .json or .csv leads file")
    q.add_argument("--llm", choices=["none", "gemini"], default="none")
    q.add_argument("--fetch-website", action="store_true", help="Fetch homepage text (best effort)")
    q.add_argument("--out", default="outputs", help="Output directory")
    return p


def cmd_qualify(args: argparse.Namespace) -> int:
    leads = dedupe_leads(load_leads(args.input_path))
    if not leads:
        print("No leads found.")
        return 1

    results = []
    for lead in leads:
        results.append(qualify_one(lead=lead, llm=args.llm, fetch_website=args.fetch_website))

    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)

    for r in results:
        write_lead_card(out_dir, r)
    write_digest(out_dir, results)

    # Console summary
    print("")
    print("id\tlabel\tscore\tconf\treview\tintent\tcompany")
    for r in results:
        print(
            f"{r.lead.id}\t{r.score.label}\t{r.score.total}\t{r.score.confidence}\t"
            f"{r.score.needs_review}\t{r.analysis.intent}\t{(r.lead.company or '')[:40]}"
        )
    print("")
    print(f"Wrote outputs to: {out_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "qualify":
        return cmd_qualify(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

