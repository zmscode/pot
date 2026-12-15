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
- `report.md`: the report every review ends with. Read it for `/pot review` and for `/pot` with no work in progress.
- `suggestions.md`: non-binding advice. Read only for `review --advice` or when asked.

Detect the language from the project: `Cargo.toml` is Rust, `build.zig` is Zig, `pyproject.toml` or `*.py` is Python, `package.json`/`tsconfig.json` is TypeScript, `Package.swift` or `*.xcodeproj` is Swift. Several languages: read each one's file.

## Commands

**`/pot`** (no argument): with work in progress in this conversation, apply the rules to it. Follow `rules.md` and the language file for every line you write or change. Run the language's check commands before saying you're done, and end with the summary format in `rules.md`. With no work in progress, run `/pot review` on the whole project.

**`/pot review [path] [--advice] [--out <file>]`**: check code against the rules. Default scope: uncommitted changes, else the path given, else the whole project.

1. Run every check command in the language file. Record each one's exact command and result; never report a check you didn't run as passing.
2. Read the code in scope against each rule. Fold lint findings in under the rule each lint enforces.
3. Find every `P<n> exception:` comment in scope and judge whether its reason holds.
4. Print the report exactly as `report.md` lays it out: same headings, same order, every finding in its line format.

Don't edit code unless asked. `--advice` adds findings from `suggestions.md`. `--out` also writes the report to a file.

**`/pot setup`**: configure the project to enforce the rules. Read `config/<language>/` and merge it into the project's files. **Merge, never overwrite:** keep existing settings, and ask before changing one that conflicts. Copy the language's no-allocation test into the project's tests, with its placeholders replaced by the real hot paths. Offer to install `config/<language>/pre-commit` as `.git/hooks/pre-commit`; don't replace an existing hook without asking. For Zig, offer `config/zig/build.zig` only when the project has no `build.zig`. Then run the check commands from the language file and report what fails; don't fix existing code unless asked.

**`/pot rules [language]`**: print the ten rules, with the language's specifics if named.

## Principles

- The rules apply to code you add or change. Don't refactor untouched code to comply; list breaks you leave.
- Never weaken a check to get past it. If a rule seems wrong for this code, stop and ask, or take an exception in the format `rules.md` gives.
- Prefer the language's own tools (compiler flags, linters) over judgment. A rule no tool checks still binds: you are the reviewer.
