"""`visafg-mock-provider` command: run the local synthetic site."""
from __future__ import annotations

import argparse

from visafg.mockprovider.server import serve
from visafg.mockprovider.site import MockSite


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="visafg-mock-provider")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--challenge",
        action="store_true",
        help="Make every center present a challenge (manual-action test).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    serve(args.host, args.port, MockSite(challenge=args.challenge))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
