"""Command-line entry point for the campaign and verification."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .experiments import MODES, ROOT, run_campaign


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cribbage exact crib value campaign")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--smoke", action="store_true", help="small end-to-end run")
    group.add_argument("--full", action="store_true", help="full campaign")
    group.add_argument("--sizing", action="store_true", help="600-pair sizing pilot")
    group.add_argument("--verify", action="store_true", help="verify committed summaries")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--n-pairs", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--outdir", type=Path, default=None)
    ap.add_argument("--arm", choices=["pimc", "model", "seat"], default=None)
    ap.add_argument("--quick", action="store_true", help="quick verification for CI")
    args = ap.parse_args(argv)

    if args.verify:
        import sys

        sys.path.insert(0, str(ROOT / "scripts"))
        from verify import verify

        return verify(outdir=args.outdir, quick=args.quick)

    if args.smoke:
        mode = "smoke"
    elif args.full:
        mode = "full"
    elif args.sizing:
        mode = "sizing"
    else:
        ap.print_help()
        return 2

    result = run_campaign(
        mode,
        workers=args.workers,
        n_pairs=args.n_pairs,
        seed=args.seed,
        outdir=args.outdir,
    )
    print(f"wrote {result['outdir']}")
    print(f"timings: {result['manifest']['timings']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
