"""Command line interface: utm-kit build|parse|strip|check."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import UtmError, build, parse, strip, validate


def _read_urls(values: list[str]) -> list[str]:
    if values == ["-"]:
        return [ln.strip() for ln in sys.stdin if ln.strip()]
    return values


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="utm-kit", description="UTM link builder, checker and stripper."
    )
    p.add_argument("--version", action="version", version=f"utm-kit {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="add UTM parameters to a URL")
    b.add_argument("url")
    b.add_argument("--source", required=True)
    b.add_argument("--medium", required=True)
    b.add_argument("--campaign", required=True)
    b.add_argument("--term")
    b.add_argument("--content")
    b.add_argument("--id", dest="campaign_id")
    b.add_argument("--keep-case", action="store_true", help="do not lowercase values")

    pa = sub.add_parser("parse", help="print the UTM parameters of URLs as JSON")
    pa.add_argument("urls", nargs="+", help="URLs, or - to read stdin")

    s = sub.add_parser("strip", help="remove tracking parameters")
    s.add_argument("urls", nargs="+", help="URLs, or - to read stdin")
    s.add_argument("--keep-utm", action="store_true")
    s.add_argument("--keep-click-ids", action="store_true")
    s.add_argument("--also", action="append", default=[], help="extra parameter to drop")

    c = sub.add_parser("check", help="validate tagged URLs; exit 1 on errors")
    c.add_argument("urls", nargs="+", help="URLs, or - to read stdin")
    c.add_argument("--json", action="store_true")
    c.add_argument("--strict", action="store_true", help="treat warnings as errors")
    c.add_argument("--allow-source", action="append", default=[], help="allowed utm_source")
    c.add_argument("--allow-medium", action="append", default=[], help="allowed utm_medium")

    args = p.parse_args(argv)
    try:
        if args.cmd == "build":
            print(
                build(
                    args.url,
                    args.source,
                    args.medium,
                    args.campaign,
                    args.term,
                    args.content,
                    args.campaign_id,
                    normalize=not args.keep_case,
                )
            )
            return 0
        if args.cmd == "parse":
            out = {u: parse(u) for u in _read_urls(args.urls)}
            print(json.dumps(out, indent=2))
            return 0
        if args.cmd == "strip":
            for u in _read_urls(args.urls):
                print(
                    strip(
                        u,
                        click_ids=not args.keep_click_ids,
                        utm=not args.keep_utm,
                        extra=tuple(args.also),
                    )
                )
            return 0
        reports = [
            validate(u, tuple(args.allow_source), tuple(args.allow_medium))
            for u in _read_urls(args.urls)
        ]
    except UtmError as exc:
        print(f"utm-kit: {exc}", file=sys.stderr)
        return 2
    bad = False
    for r in reports:
        if not r.ok or (args.strict and r.issues):
            bad = True
    if args.json:
        print(json.dumps([r.as_dict() for r in reports], indent=2))
    else:
        for r in reports:
            print(f"{'OK  ' if r.ok else 'FAIL'} {r.url}")
            for i in r.issues:
                print(f"     {i}")
    return 1 if bad else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
