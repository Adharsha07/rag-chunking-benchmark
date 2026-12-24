"""Command line interface: ``python -m ragbench run``."""
from __future__ import annotations

import argparse
import json
import sys

from .benchmark import Pricing, analyze, rank_results, run_benchmark
from .chunkers import default_strategies
from .data import load_corpus


def format_table(results) -> str:
    k = results[0].k if results else 3
    header = (
        f"| strategy | chunks | avg tokens | recall@1 | recall@{k} | multi-part@{k} | MRR | "
        f"context tokens | $ per 1k queries | split answers |"
    )
    sep = "|" + "---|" * 10
    rows = [header, sep]
    for r in rank_results(results):
        rows.append(
            f"| {r.name} | {r.n_chunks} | {r.avg_chunk_tokens:.0f} | {r.recall_at_1:.0%} | "
            f"{r.recall_at_k:.0%} | {r.recall_multi_part:.0%} | {r.mrr:.2f} | {r.avg_context_tokens:.0f} | "
            f"{r.llm_cost_per_1k_queries:.2f} | {r.split_evidence} |"
        )
    return "\n".join(rows)


def cmd_run(args) -> int:
    pricing = Pricing(llm_input_per_million=args.price)
    results = run_benchmark(k=args.k, pricing=pricing)
    analysis = analyze(results)
    if args.json:
        payload = {
            "results": [r.to_dict() for r in rank_results(results)],
            "winner": analysis.winner.name,
            "best_value": analysis.best_value.name,
            "pareto_front": [r.name for r in analysis.front],
            "findings": analysis.findings,
        }
        print(json.dumps(payload, indent=2))
        return 0
    print(format_table(results))
    print()
    print(f"Winner: {analysis.winner.name}")
    print(f"Best value: {analysis.best_value.name}")
    print("Pareto front (recall vs context): " + ", ".join(r.name for r in analysis.front))
    print()
    for line in analysis.findings:
        print(f"- {line}")
    return 0


def cmd_chunks(args) -> int:
    strategies = default_strategies()
    if args.strategy not in strategies:
        print(f"unknown strategy {args.strategy!r}; choose from: {', '.join(strategies)}", file=sys.stderr)
        return 2
    corpus = load_corpus()
    if args.doc not in corpus:
        print(f"unknown doc {args.doc!r}; choose from: {', '.join(corpus)}", file=sys.stderr)
        return 2
    for c in strategies[args.strategy].chunk(args.doc, corpus[args.doc]):
        print(f"--- chunk {c.index} ({c.tokens} tokens, chars {c.start}-{c.end})")
        print(c.text)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ragbench", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="benchmark every strategy")
    run.add_argument("--k", type=int, default=3, help="chunks passed to the model per question")
    run.add_argument("--price", type=float, default=3.0, help="LLM input price, $ per million tokens")
    run.add_argument("--json", action="store_true", help="print machine-readable JSON")
    run.set_defaults(func=cmd_run)
    ch = sub.add_parser("chunks", help="print how one strategy chunks one document")
    ch.add_argument("strategy")
    ch.add_argument("doc")
    ch.set_defaults(func=cmd_chunks)
    args = parser.parse_args(argv)
    if getattr(args, "k", 1) < 1:
        parser.error("--k must be at least 1")
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
