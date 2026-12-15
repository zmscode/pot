"""Checks check_exceptions.py: good exceptions pass; unmarked, misspelt and vague ones don't.

Each case is a snippet given to `check_text`; the last tests run the command on real folders.
Run with `python3 -m unittest`.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_exceptions import LANGUAGES, check_text

SCRIPT = Path(__file__).with_name("check_exceptions.py")
GOOD = "P2 exception: this loop MAY run forever, because it is the server. It MUST stop on SIGTERM."


def problems(text: str, suffix: str = ".swift") -> list[tuple[int, str]]:
    return check_text(text, LANGUAGES[suffix])


class Marked(unittest.TestCase):
    def test_endless_loops_need_an_exception(self) -> None:
        for suffix, comment, loop in (
            (".swift", "//", "while true {"),
            (".rs", "//", "while true {"),
            (".zig", "//", "while (true) {"),
            (".ts", "//", "while (true) {"),
            (".js", "//", "for (;;) {"),
            (".py", "#", "while True:"),
        ):
            with self.subTest(suffix):
                self.assertEqual(len(problems(loop, suffix)), 1)
                self.assertEqual(problems(f"{comment} {GOOD}\n{loop}", suffix), [])
                self.assertEqual(problems(f"{loop} {comment} {GOOD}", suffix), [])

    def test_waivers_need_an_exception(self) -> None:
        for suffix, waiver in (
            (".swift", "// swift-format-ignore: NeverForceUnwrap\nlet a = b!"),
            (".ts", "// oxlint-disable-next-line no-eval\neval(a)"),
            (".ts", "// @ts-expect-error\na()"),
            (".py", "a()  # noqa: S101"),
            (".py", "a()  # type: ignore[arg-type]"),
            (".rs", "#[allow(dead_code)]\nfn a() {}"),
            (".zig", "// zig fmt: off"),
        ):
            with self.subTest(waiver):
                self.assertEqual(len(problems(waiver, suffix)), 1)

    def test_the_exception_must_be_for_the_rule_broken(self) -> None:
        wrong = GOOD.replace("P2", "P7")
        self.assertEqual(len(problems(f"// {wrong}\nwhile true {{")), 1)

    def test_the_exception_must_be_directly_above(self) -> None:
        for between in ("", "let a = 1"):
            with self.subTest(between):
                self.assertEqual(len(problems(f"// {GOOD}\n{between}\nwhile true {{")), 1)
        self.assertEqual(
            problems(f"// {GOOD.replace('P2', 'P6')}\n@MainActor\nclass A: @unchecked S {{"), []
        )

    def test_a_file_wide_exception_covers_the_file(self) -> None:
        wide = GOOD.replace("exception:", "exception (this file):")
        self.assertEqual(problems(f"// {wide}\n\nwhile true {{\n}}\nwhile true {{"), [])

    def test_a_file_wide_exception_does_not_cover_a_waiver_elsewhere(self) -> None:
        wide = GOOD.replace("exception:", "exception (this file):")
        waiver = "// swift-format-ignore: NeverForceUnwrap"
        self.assertEqual(problems(f"// {wide}\n{waiver}"), [])
        self.assertEqual(len(problems(f"// {wide}\n\n{waiver}")), 1)

    def test_strings_and_comments_are_not_code(self) -> None:
        self.assertEqual(problems('print("while true {")\n// while true is endless'), [])
        self.assertEqual(problems("a = 'while True:'", ".py"), [])


class Worded(unittest.TestCase):
    def test_each_part_is_asked_for(self) -> None:
        for part, word in (("MAY", "can"), ("because", "as"), ("MUST", "will")):
            with self.subTest(part):
                found = problems(f"// {GOOD.replace(part, word)}\nwhile true {{")
                self.assertEqual(len(found), 1)
                self.assertIn(part, found[0][1])

    def test_key_words_are_capitals(self) -> None:
        self.assertEqual(len(problems(f"// {GOOD.lower().replace('p2', 'P2')}")), 1)

    def test_may_not_is_refused(self) -> None:
        self.assertIn("MUST NOT", problems(f"// {GOOD} It MAY NOT block.")[0][1])

    def test_it_can_run_over_several_lines(self) -> None:
        text = "// " + GOOD.replace(", ", ",\n// ").replace(". ", ".\n// ")
        self.assertEqual(text.count("\n"), 2)
        self.assertEqual(problems(f"{text}\nwhile true {{"), [])
        self.assertEqual(problems(f"/*\n * {GOOD}\n */"), [])

    def test_the_next_comment_does_not_lend_its_words(self) -> None:
        first, _, rest = GOOD.partition(". ")
        self.assertEqual(len(problems(f"// {first}.\n\n// {rest}")), 1)
        self.assertEqual(len(problems(f"// {first}.\n// {GOOD}")), 1)

    def test_rust_attributes(self) -> None:
        one = f'#[expect(dead_code, reason = "{GOOD}")]'
        self.assertEqual(problems(one, ".rs"), [])
        split = GOOD.replace(". ", ". \\\n\t")
        self.assertEqual(problems(f'#![expect(\n\tdead_code,\n\treason = "{split}"\n)]', ".rs"), [])
        self.assertEqual(len(problems(one.replace("MUST", "will"), ".rs")), 1)


class Misspelt(unittest.TestCase):
    def test_near_misses_are_reported(self) -> None:
        for marker in (
            "p2 exception:",
            "P2 Exception:",
            "P2 exception",
            "P2 exception -",
            "P11 exception:",
            "P0 exception:",
            "P 2 exception:",
            "P2 exception (whole file):",
            "Exception to P2:",
        ):
            with self.subTest(marker):
                self.assertEqual(len(problems("// " + GOOD.replace("P2 exception:", marker))), 1)

    def test_a_buried_marker_is_reported(self) -> None:
        self.assertEqual(len(problems(f"// Note: {GOOD}")), 1)

    def test_prose_is_left_alone(self) -> None:
        self.assertEqual(
            problems("// Needs a P2 exception, or a limit.\n// throws an exception"), []
        )


class Command(unittest.TestCase):
    def run_on(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments], capture_output=True, text=True, check=False
        )

    def test_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_on(folder).returncode, 0)
            bad = Path(folder, "a.swift")
            bad.write_text("while true {\n", encoding="utf-8")
            result = self.run_on(folder)
            self.assertEqual(result.returncode, 1)
            self.assertIn(f"{bad}:1: ", result.stdout)
            bad.write_bytes(b"\xff\xfe")
            self.assertEqual(self.run_on(folder).returncode, 2)
            self.assertEqual(self.run_on(str(Path(folder, "none"))).returncode, 2)

    def test_git_ignored_files_are_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q", folder], check=True)
            Path(folder, ".gitignore").write_text("b.swift\n", encoding="utf-8")
            for name in ("a.swift", "b.swift"):
                Path(folder, name).write_text("while true {\n", encoding="utf-8")
            self.assertEqual(self.run_on(folder).stdout.count("\n"), 1)

    def test_this_repository_passes(self) -> None:
        result = self.run_on(str(SCRIPT.parent))
        self.assertEqual((result.returncode, result.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
