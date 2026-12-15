#!/usr/bin/env python3
"""Check that every exception to pot's rules is marked, and worded as rules.md asks.

Usage: check_exceptions.py [path ...]   (default: the current directory)

Reports, one per line as `path:line: problem`:
- a marker that isn't written `P<n> exception:` or `P<n> exception (this file):`
- an exception that doesn't say what the code MAY do, because of what, and what MUST hold
- an endless loop, lint waiver or unchecked cast with no exception on it

Exits 0 when there are none, 1 when there are some, 2 when a path can't be checked.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

SLASH = re.compile(r"//[/!]?|/\*+!?")
HASH = re.compile(r"#")
ANY_RULE = frozenset(range(1, 11))

MARKER = re.compile(r"P(?P<rule>10|[1-9]) exception(?P<file> \(this file\))?: \S")
# A comment that starts out as an exception, or has one further in.
NEAR = re.compile(r"P\s?\d+[\s-]+exception\b|exception\s*(to|:|for)\s*P\s?\d+\b", re.IGNORECASE)
BURIED = re.compile(r"\bP\d+ exception( \(this file\))?:")
REASON_LINE = re.compile(r'reason\s*=\s*"(?P<text>P\s?\d+.*)')
SKIPPED_DIRS = frozenset({".git", ".build", "build", "node_modules", "target", "zig-out", ".venv"})


@dataclass(frozen=True)
class Break:
    """Code or a waiver that only an exception to one of `rules` allows."""

    pattern: re.Pattern[str]
    rules: frozenset[int]
    name: str
    in_comment: bool = False


@dataclass(frozen=True)
class Language:
    comment: re.Pattern[str]
    strings: re.Pattern[str]
    breaks: tuple[Break, ...]


@dataclass
class Line:
    """A source line, split into its code and its comment."""

    code: str
    comment: str | None


@dataclass
class Marked:
    """The exceptions found in a file: by line, and for the whole file."""

    lines: dict[int, int] = field(default_factory=dict)
    whole_file: set[int] = field(default_factory=set)


def _break(pattern: str, rules: set[int], name: str) -> Break:
    return Break(re.compile(pattern), frozenset(rules), name)


def _waiver(pattern: str) -> Break:
    return Break(re.compile(pattern), ANY_RULE, "a lint waiver", in_comment=True)


DOUBLE = re.compile(r'"(?:\\.|[^"\\])*"')
ANY_QUOTE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`')

SWIFT = Language(
    SLASH,
    DOUBLE,
    (
        _break(r"\bwhile\s+true\b", {2}, "an endless loop"),
        _break(
            r"\bnonisolated\(unsafe\)|@unchecked\b|@preconcurrency\b", {6, 9}, "unchecked state"
        ),
        _break(r"\bunsafeBitCast\(", {9}, "an unchecked cast"),
        _waiver(r"^swift-format-ignore"),
    ),
)
RUST = Language(
    SLASH,
    DOUBLE,
    (
        _break(r"\bwhile\s+true\b", {2}, "an endless loop"),
        Break(re.compile(r"#!?\[(allow|expect)\("), ANY_RULE, "a lint waiver"),
    ),
)
PYTHON = Language(
    HASH,
    ANY_QUOTE,
    (
        _break(r"\bwhile\s+(True|1)\s*:", {2}, "an endless loop"),
        _waiver(r"^(ruff:\s*)?noqa\b|^type:\s*ignore"),
    ),
)
TYPESCRIPT = Language(
    SLASH,
    ANY_QUOTE,
    (
        _break(r"\bwhile\s*\(\s*true\s*\)|\bfor\s*\(\s*;\s*;", {2}, "an endless loop"),
        _waiver(r"^(oxlint|eslint)-disable|^@ts-(ignore|expect-error|nocheck)"),
    ),
)
ZIG = Language(
    SLASH,
    DOUBLE,
    (
        _break(r"\bwhile\s*\(\s*true\s*\)", {2}, "an endless loop"),
        _break(r"@(ptrCast|intFromPtr|ptrFromInt|alignCast)\(", {9}, "an unchecked cast"),
        _waiver(r"^zig fmt: off"),
    ),
)
LANGUAGES = {
    ".swift": SWIFT,
    ".rs": RUST,
    ".py": PYTHON,
    ".zig": ZIG,
    **dict.fromkeys((".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"), TYPESCRIPT),
}


def split_lines(text: str, language: Language) -> list[Line]:
    """Split each line of `text` into code and comment, with strings blanked out."""
    lines: list[Line] = []
    in_block = False
    for raw in text.splitlines():
        blanked = language.strings.sub(lambda m: '"' + " " * (len(m[0]) - 2) + '"', raw)
        if in_block:
            lines.append(Line("", raw.strip().removeprefix("*").removesuffix("*/").strip()))
            in_block = "*/" not in raw
            continue
        start = language.comment.search(blanked)
        if start is None:
            lines.append(Line(blanked, None))
            continue
        comment = raw[start.end() :].strip().removesuffix("*/").strip()
        lines.append(Line(blanked[: start.start()], comment))
        in_block = start[0].startswith("/*") and "*/" not in blanked[start.end() :]
    assert len(lines) == len(text.splitlines()), "each line is split once"
    return lines


def comment_text(lines: list[Line], index: int) -> str:
    """The exception that starts at `index`: its line, and the comment lines that carry on."""
    assert lines[index].comment is not None, "an exception is in a comment"
    parts = [lines[index].comment or ""]
    if lines[index].code.strip():
        return parts[0]
    for line in lines[index + 1 :]:
        if line.code.strip() or not line.comment or MARKER.match(line.comment):
            break
        parts.append(line.comment)
    return " ".join(parts)


def wording_problem(text: str) -> str | None:
    """What an exception's wording lacks, or None when it has every part."""
    if re.search(r"\bMAY NOT\b", text):
        return "`MAY NOT` can be read two ways: write `MUST NOT`"
    missing = [
        part
        for part, pattern in (
            ("what the code `MAY` do", r"\bMAY\b"),
            ("why (`because`)", r"\bbecause\b"),
            ("what `MUST` hold to keep it safe", r"\bMUST\b"),
        )
        if not re.search(pattern, text)
    ]
    return f"the exception doesn't say {', or '.join(missing)}" if missing else None


def reason_text(raw: list[str], index: int) -> str | None:
    """The exception in a Rust attribute's `reason = "..."` starting on this line, if any."""
    found = REASON_LINE.search(raw[index])
    if found is None:
        return None
    text = found["text"]
    for line in raw[index + 1 :]:
        if '"' in text:
            break
        text = text.removesuffix("\\") + " " + line.strip()
    return text.partition('"')[0]


def check_markers(raw: list[str], lines: list[Line], marked: Marked) -> Iterator[tuple[int, str]]:
    """Yield each badly written exception, and note every good one's place in `marked`."""
    for index, line in enumerate(lines):
        reason = reason_text(raw, index)
        start = line.comment if reason is None else reason
        if not start:
            continue
        found = MARKER.match(start)
        if found is None:
            if NEAR.match(start):
                yield index, "write the marker as `P<n> exception: `, with n from 1 to 10"
            elif BURIED.search(start):
                yield index, "an exception starts its comment"
            continue
        rule = int(found["rule"])
        if found["file"]:
            marked.whole_file.add(rule)
        marked.lines[index] = rule
        problem = wording_problem(reason or comment_text(lines, index))
        if problem:
            yield index, problem


def exception_rules(lines: list[Line], index: int, marked: Marked) -> set[int]:
    """The rules excepted on line `index`, or in the comments directly above it."""
    rules: set[int] = set()
    if index in marked.lines:
        rules.add(marked.lines[index])
    for above in range(index - 1, -1, -1):
        code = lines[above].code.strip()
        if code and not code.startswith(("@", "#[")):
            break
        if not code and lines[above].comment is None:
            break
        if above in marked.lines:
            rules.add(marked.lines[above])
    # A Rust attribute carries its exception inside it.
    if re.match(r"\s*#!?\[", lines[index].code):
        for below in range(index, len(lines)):
            if below in marked.lines:
                rules.add(marked.lines[below])
            if "]" in lines[below].code:
                break
    return rules


def check_text(text: str, language: Language) -> list[tuple[int, str]]:
    """Every problem in a file's `text`, as (line number, problem)."""
    raw = text.splitlines()
    lines = split_lines(text, language)
    marked = Marked()
    problems = list(check_markers(raw, lines, marked))
    for index, line in enumerate(lines):
        for rule_break in language.breaks:
            where = (line.comment or "") if rule_break.in_comment else line.code
            if not rule_break.pattern.search(where):
                continue
            excepted = exception_rules(lines, index, marked)
            # A waiver needs its own: one for the whole file may be about something else.
            if rule_break.rules != ANY_RULE:
                excepted |= marked.whole_file
            if rule_break.rules.isdisjoint(excepted):
                names = " or ".join(f"P{n}" for n in sorted(rule_break.rules))
                wanted = "an" if rule_break.rules == ANY_RULE else f"a {names}"
                problems.append((index, f"{rule_break.name} needs {wanted} exception on it"))
    assert all(0 <= index < len(lines) for index, _ in problems), "each problem has a line"
    return sorted((index + 1, problem) for index, problem in problems)


def source_files(root: Path) -> list[Path]:
    """The source files at `root`: what git tracks or would add, else every file there."""
    if root.is_file():
        return [root]
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others"]
    command.append("--exclude-standard")
    # P10 exception: this call MAY waive the subprocess lint, because git has to list the files.
    # It MUST NOT go through a shell, and `root` MUST stay one argument, after `-C`.
    listed = subprocess.run(command, capture_output=True, check=False)  # noqa: S603
    if listed.returncode == 0:
        names = {os.fsdecode(name) for name in listed.stdout.split(b"\0") if name}
        files = [root / name for name in names]
    else:
        files = [p for p in root.rglob("*") if SKIPPED_DIRS.isdisjoint(p.relative_to(root).parts)]
    return sorted(p for p in files if p.suffix in LANGUAGES and p.is_file())


def main(arguments: list[str]) -> int:
    roots = [Path(argument) for argument in arguments or ["."]]
    count = 0
    checked = 0
    for root in roots:
        if not root.exists() or (root.is_file() and root.suffix not in LANGUAGES):
            print(f"{root}: not a folder, or a file in a language pot knows", file=sys.stderr)
            return 2
        for path in source_files(root):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                print(f"{path}: can't be read: {error}", file=sys.stderr)
                return 2
            checked += 1
            for line, problem in check_text(text, LANGUAGES[path.suffix]):
                print(f"{path}:{line}: {problem}")
                count += 1
    print(f"{count} problem(s) in {checked} file(s)", file=sys.stderr)
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
