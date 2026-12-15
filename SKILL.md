---
name: pot
description: Power of Ten rules for safety-critical code in Rust, Zig, Python, TypeScript and Swift, adapted from Holzmann's NASA/JPL "Power of Ten" and TigerStyle. Use when the user types /pot, asks to apply Power of Ten / P10 / Holzmann / safety-critical / TigerStyle rules, or asks to write, review, or configure code to these rules.
---

# pot: Power of Ten

Ten rules, one file per language. Load only what the task needs.

## Files

- `rules.md`: the ten rules (P1–P10), the exception format, the finish checklist. Always read it.
- `lang/<language>.md`: how each rule reads in that language, the check commands, the lints that enforce it. Read the one for the code at hand.
- `examples/<language>.md`: a no/yes code pair per rule. Read when writing code to a rule you're unsure of, or to show the fix in a review.
- `config/<language>/`: drop-in lint and build config. Read only for `setup`.
- `report.md`: the format of the report every review writes. Read it for `/pot review` and for `/pot` with no work in progress.
- `check_exceptions.py`: checks that exceptions are marked, and worded as `rules.md` says. It's one of every language's check commands; `<pot>` in them is this folder.
- `suggestions.md`: non-binding advice. Read only for `review --advice` or when asked.

Detect the language from the project: `Cargo.toml` is Rust, `build.zig` is Zig, `pyproject.toml` or `*.py` is Python, `package.json`/`tsconfig.json` is TypeScript, `Package.swift` or `*.xcodeproj` is Swift. Several languages: read each one's file.

## Commands

**`/pot`** (no argument): with work in progress in this conversation, apply the rules to it. Follow `rules.md` and the language file for every line you write or change. Run the language's check commands before saying you're done, and end with the summary format in `rules.md`. With no work in progress, run `/pot review` on the whole project.

**`/pot review [path] [--passes <n>] [--advice] [--out <file>]`**: check code against the rules in several passes, and write the result to `report.md` in the project. Scope: the path given, else uncommitted changes, else the whole project.

1. List every source and test file in scope (`git ls-files`, plus new files). This list is what coverage is counted against.
2. Run the passes below. **Start every pass by running every check command in the language file** (lint, build, tests). Record each exact command and result, and never report a check you didn't run as passing.
3. After each pass, write the report so far to the file, so an interrupted review keeps its work.
4. Stop when a pass from the third on finds nothing new, or after 5 passes. `--passes <n>` runs exactly `n`, from 1 to 10.
5. Print the final report exactly as `report.md` (the one beside this file) lays it out: same headings, same order, every finding in its line format.

| Pass | Focus |
| --- | --- |
| 1. Read | Read every listed file in full, against all ten rules. Searching a file isn't reading it. Judge every `P<n> exception:` comment: is its reason true, and does the code keep its `MUST`? |
| 2. Break | For each assertion, unwrap, loop, queue and event handler, ask what could make it fail: a user action, a file, another program, a call made twice or during another, a slow or missing answer. An assertion that any of these can trigger is a P5 finding. |
| 3. Confirm | Open each finding's line again and drop what doesn't hold. Search for each finding's pattern elsewhere. Reproduce the high ones in a throwaway copy where that's safe. |
| 4 onwards | Repeat pass 2 on the files with the most findings and the ones they call. |

- **Build from clean in pass 3** (or the last pass, with fewer), into a temporary folder where the tool allows it: a repeated build that compiles nothing can't show a warning.
- A check that passes in one pass and fails in another, on the same code, is flaky. It counts as failing.
- If the code changes during the review, start again from pass 1.
- Can't read every file? Say which are unread in the report. Never describe a partial review as complete.
- **An earlier report:** after pass 1, so it doesn't steer the reading, check each of its findings. One that still holds goes in the new report.

Don't edit code unless asked, and don't commit the report. `--advice` adds findings from `suggestions.md`. `--out` writes the report somewhere else.

**`/pot setup`**: configure the project to enforce the rules. Read `config/<language>/` and merge it into the project's files. **Merge, never overwrite:** keep existing settings, and ask before changing one that conflicts. Copy the language's no-allocation test into the project's tests, with its placeholders replaced by the real hot paths. Offer to install `config/<language>/pre-commit` as `.git/hooks/pre-commit`, with `check_exceptions.py` copied beside it; don't replace an existing hook without asking. For Zig, offer `config/zig/build.zig` only when the project has no `build.zig`. Then run the check commands from the language file and report what fails; don't fix existing code unless asked.

**`/pot rules [language]`**: print the ten rules, with the language's specifics if named.

## Principles

- The rules apply to code you add or change. Don't refactor untouched code to comply; list breaks you leave.
- Never weaken a check to get past it. If a rule seems wrong for this code, stop and ask, or take an exception in the format `rules.md` gives.
- Prefer the language's own tools (compiler flags, linters) over judgment. A rule no tool checks still binds: you are the reviewer.
