"""CLI for akomize."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from akomize import __version__
from akomize.akn import to_akn_xml
from akomize.model import Document, DocumentMeta
from akomize.pdf import OutlineItem, extract_outline
from akomize.profiles.colorado import sections_from_outline


def _outline_to_plain(items: list[OutlineItem]) -> list[dict[str, object]]:
    return [
        {
            "title": item.title,
            "page": item.page,
            "children": _outline_to_plain(item.children),
        }
        for item in items
    ]


def cmd_outline(args: argparse.Namespace) -> int:
    items = extract_outline(args.pdf)
    print(json.dumps(_outline_to_plain(items), indent=2))
    return 0


def cmd_skeleton(args: argparse.Namespace) -> int:
    items = extract_outline(args.pdf)
    meta = DocumentMeta(
        title=args.title,
        country=args.country,
        locality=args.locality,
        document_type="doc",
        subtype=args.subtype,
        language=args.language,
        source_href=str(Path(args.pdf).resolve()),
        source_title=args.title,
    )
    document = Document(meta=meta, body=sections_from_outline(items))
    print(to_akn_xml(document))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="akomize")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    outline = subparsers.add_parser("outline", help="Print PDF bookmarks as JSON")
    outline.add_argument("pdf", type=Path)
    outline.set_defaults(func=cmd_outline)

    skeleton = subparsers.add_parser(
        "skeleton",
        help="Generate Akoma Ntoso skeleton XML from PDF bookmarks",
    )
    skeleton.add_argument("pdf", type=Path)
    skeleton.add_argument("--title", required=True)
    skeleton.add_argument("--country", default="us")
    skeleton.add_argument("--locality")
    skeleton.add_argument("--subtype", default="regulation")
    skeleton.add_argument("--language", default="eng")
    skeleton.set_defaults(func=cmd_skeleton)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
