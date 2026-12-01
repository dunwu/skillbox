import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "references" / "methodology.md"
DEFAULT_OUTPUT = ROOT / "references" / "evidence-registry.md"
METHOD_RE = re.compile(r"^### (.+) · ([SABC](?:/[SABC])?)\s*$", re.M)
SECTION_RE = re.compile(r"^#{1,3} ", re.M)
ORIGIN_RE = re.compile(r"\*\*Origin\*\*:\s*`([^`]+)`")
SCOPE_RE = re.compile(r"\*\*Evidence scope\*\*:\s*(.+)")
SOURCE_RE = re.compile(r"\[([^\]]+)\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)")


def parse_methods(text):
    matches = list(METHOD_RE.finditer(text))
    methods = []
    for position, match in enumerate(matches):
        next_method = matches[position + 1].start() if position + 1 < len(matches) else len(text)
        heading = SECTION_RE.search(text, match.end())
        end = min(next_method, heading.start()) if heading else next_method
        block = text[match.start():end]
        origin = ORIGIN_RE.search(block)
        scope = SCOPE_RE.search(block)
        source = SOURCE_RE.search(block)
        methods.append({
            "name": match.group(1),
            "grade": match.group(2),
            "origin": origin.group(1) if origin else "",
            "scope": re.findall(r"`([^`]+)`", scope.group(1)) if scope else [],
            "source": (source.group(1), source.group(2)) if source else None,
            "has_evidence_paragraph": "**Evidence**:" in block,
        })
    return methods


def source_type(url):
    host = urlparse(url).netloc.lower()
    if host == "doi.org":
        return "Research DOI"
    if host == "en.wikipedia.org":
        return "Encyclopedia"
    if host == "ctl.stanford.edu":
        return "University guide"
    if host == "book.douban.com":
        return "Book page"
    if host == "www.buildingasecondbrain.com":
        return "Official book site"
    if host == "www.bilibili.com":
        return "Video"
    if any(name in host for name in (
        "zhihu.com", "sspai.com", "pingcode.com", "wondershare.cn", "mbalib.com", "woshipm.com"
    )):
        return "Practice article"
    return "External reference"


def audit_status(method):
    if "direct-method" in method["scope"]:
        return "Direct-method; primary source requires audit"
    if "core-mechanism" in method["scope"]:
        return "Core-mechanism; scope requires audit"
    if method["source"] is None:
        return "No representative link; metadata only"
    return "Representative source only; not independently audited"


def escape_cell(value):
    return value.replace("|", "\\|")


def render_registry(text):
    methods = parse_methods(text)
    lines = [
        "# Evidence Registry",
        "",
        "> Inventory of the 51 declared evidence claims. This file makes the current evidence "
        "surface inspectable; it is not a completed systematic review. External source bodies "
        "were not independently re-audited on 2026-12-01.",
        ">",
        "> Generated from [methodology.md](methodology.md). Regenerate with "
        "`python scripts/evidence_registry.py --write`; verify with `--check`.",
        "",
        "## Registry",
        "",
        "| # | Method | Grade | Origin | Evidence scope | Representative source | Source type | Audit status |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for number, method in enumerate(methods, 1):
        source = method["source"]
        source_cell = f"[{escape_cell(source[0])}]({source[1]})" if source else "None"
        source_kind = source_type(source[1]) if source else "None"
        scope = " + ".join(f"`{value}`" for value in method["scope"])
        lines.append(
            f"| {number} | {escape_cell(method['name'])} | {method['grade']} | "
            f"`{method['origin']}` | {scope} | {source_cell} | {source_kind} | "
            f"{audit_status(method)} |"
        )

    direct = sum("direct-method" in method["scope"] for method in methods)
    with_evidence = sum(method["has_evidence_paragraph"] for method in methods)
    with_link = sum(method["source"] is not None for method in methods)
    lines.extend([
        "",
        "## Audit Snapshot",
        "",
        f"- Registered methods: {len(methods)}",
        f"- Direct-method claims requiring primary-source audit: {direct}",
        f"- Methods with an explicit local Evidence paragraph: {with_evidence}",
        f"- Methods with a representative external link: {with_link}",
        f"- Methods without a representative external link: {len(methods) - with_link}",
        "- Independent source-body audits completed for this registry: 0",
        "",
        "A row is an inventory entry, not proof that its linked source supports the stated scope. "
        "Promotion of a grade or evidence scope requires a separately recorded source audit.",
        "",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate or check the evidence registry.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--write", action="store_true", help="write the generated registry")
    parser.add_argument("--check", action="store_true", help="check the registry is in sync")
    args = parser.parse_args(argv)

    if not args.source.exists():
        print(f"SKIP: source document not found: {args.source}")
        return 0
    rendered = render_registry(args.source.read_text(encoding="utf-8-sig"))
    if args.write:
        args.output.write_text(rendered, encoding="utf-8")
        print(f"PASS: wrote {args.output}")
        return 0
    if args.check:
        current = args.output.read_text(encoding="utf-8-sig") if args.output.exists() else ""
        if current != rendered:
            print(f"FAIL: evidence registry is out of sync: {args.output}")
            return 1
        print("PASS: evidence registry is in sync")
        return 0

    methods = parse_methods(args.source.read_text(encoding="utf-8-sig"))
    print(f"PASS: evidence inventory methods: {len(methods)}")
    print(f"PASS: direct-method audit queue: {sum('direct-method' in item['scope'] for item in methods)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
