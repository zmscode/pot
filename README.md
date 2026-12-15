# pot

Power of Ten rules for Rust, Zig, Python, TypeScript and Swift: one source of truth, as markdown an agent reads and applies to a project. No binary, nothing to build; one Python script checks the exception comments.

Gerard Holzmann's [Power of Ten](https://spinroot.com/gerard/pdf/P10.pdf), with parts of TigerBeetle's [TigerStyle](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md), adapted to each language. Successor to `guardian`, cut back to the rules and the native tools that enforce them.

## Layout

| Path                 | What it is                                                         |
| -------------------- | ------------------------------------------------------------------ |
| `rules.md`           | The ten rules, exceptions, the finish checklist. Language-neutral. |
| `report.md`          | The fixed format of the report every review writes.                |
| `check_exceptions.py` | Checks that exceptions are marked, and worded with RFC 2119 key words. |
| `suggestions.md`     | Non-binding advice. Kept short.                                    |
| `lang/<language>.md` | Each rule in that language, its check commands, the lints for it.  |
| `examples/<lang>.md` | A no/yes code pair per rule, for reference.                        |
| `config/<language>/` | Drop-in lint config, no-allocation test, pre-commit hook; Zig `build.zig`. |
| `SKILL.md`           | The Claude Code skill: `/pot`, `/pot review`, `/pot setup`.        |

## Install the skill

As a Claude Code plugin:

```bash
claude plugin install pot --marketplace zmscode/pot
```

Update later with `claude plugin marketplace update pot && claude plugin update pot@pot`.

Or, from a local clone, symlink it so edits show up at once:

```bash
ln -s /Volumes/Code/pot ~/.claude/skills/pot
```

## Review a project

`/pot review` makes several passes over the code (at least three by default), running the lint, build and test commands in each one. It writes the result to `report.md` at the project root, replacing only its own earlier reports. The report says which files were read and what each pass found. Add `report.md` to `.gitignore` to keep it out of commits.

## Use in a project without the skill

Point the project's AGENTS.md or CLAUDE.md at the rules:

```markdown
Follow /Volumes/Code/pot/rules.md and /Volumes/Code/pot/lang/rust.md for all code you write or change.
```

## Check exceptions

```bash
python3 check_exceptions.py <project>
```

Needs Python 3.9 or later and nothing else. Exits 1 if an exception is missing, misspelt or vague. Its own tests: `python3 -m unittest`.

## Ground rules for changing pot

- **Ten rules, only ten.** A new idea replaces a rule or goes in `suggestions.md`.
- Keep each language file under about 150 lines: an agent loads it on every task.
- A rule says what and why in `rules.md`; how, and which tool checks it, in `lang/`.
- Enforce with the language's own tools before writing any of our own.

## Later, maybe

In order, only if the markdown proves not enough:

1. A thin linter for what native linters miss: assertion count (P5), function length where no lint exists (P4).
2. An opt-in Claude Code hook that warns on `Stop`, never blocks.
3. Cross-file recursion detection (P1).
