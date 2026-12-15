# Report format

Every `/pot review` ends with this report, in this order, with these headings. Don't add sections, and don't drop a section because it's empty: write "none".

Write it to `report.md` at the project root (or the `--out` file), and print it in the reply. Replace an existing `report.md` only if its first line starts with `# pot report:`; otherwise it's someone else's file, so write `pot-report.md` instead. The report file itself is never in scope and doesn't make the project dirty.

## Severity

Each finding gets one:

- **high**: can crash, hang, lose or corrupt data, or grow without limit in production. Examples: a force unwrap of outside data, an unbounded queue, recursion on input, a swallowed write error.
- **medium**: breaks a rule in a way that hides bugs or blocks testing. Examples: an `assert` that should ship, a mutable global, a function over 60 lines, a guessed delay.
- **low**: breaks a rule with little risk. Examples: a missing named limit on a small fixed loop, a stored closure that could be a protocol, a lint finding.

Sort findings by severity, then by path and line.

## Finding line

```
- [<severity>] <path>:<line>: <problem>. <fix>.
```

- The path is relative to the project root. The line is the first line of the problem.
- One finding per place. A pattern repeated across many places is one finding at its worst place, ending with `(+<n> more: <how to find them>)`, for example `(+14 more: grep -n 'asyncAfter' Sources)`.
- List at most 15 findings per rule. Fold the rest into the last line as above.
- Lint output goes under the rule its lint enforces, not in a separate list.

## Sections

- **Coverage:** files read in full, out of every file in scope. A file that was only searched is unread. Name the unread files, or their folders when there are more than 10.
- **Verdict:** PASS only with no high findings, every check passing and no unread files.
- **Passes:** one row per pass, in order. "New" counts findings first made in that pass; "dropped" counts earlier ones it disproved.
- **Checks:** one row per check command in the language file, with its result over all passes. A check that failed in any pass is failing; say in which. A check that wasn't run says so and why; it counts as failing.
- **Findings:** one section per rule with findings, in rule order. Rules with no findings get no section; the summary table shows their zeros.
- **Exceptions:** every `P<n> exception:` comment in scope. Exceptions with the same rule and the same reason share one row, with every place listed. An exception that `check_exceptions.py` rejects is a low finding under its own rule; one whose `MUST` the code breaks is a high one.
- **Fix first:** at most 5, in the order to do them. A change that unblocks others, such as adding tests or splitting core from UI, comes before the changes it unblocks.

A `|` inside a table cell breaks the table: write `\|`.

## Template

```markdown
# pot report: <project name>

**Scope:** <path, "uncommitted changes", or "whole project"> at <short commit hash><, dirty if uncommitted changes>
**Languages:** <language (lang/<language>.md)>, ...
**Date:** <YYYY-MM-DD>
**Coverage:** <r> of <f> files read in full<; unread: files or folders>

## Verdict

**<PASS or FAIL>**: <n> findings (<h> high, <m> medium, <l> low); <k> of <c> checks failing.

## Passes

| Pass | Focus                          | Checks              | New | Dropped |
| ---- | ------------------------------ | ------------------- | --- | ------- |
| 1    | <read, break, confirm, repeat> | <pass, or failures> | 0   | 0       |

## Checks

| Check                                  | Command           | Result                                                       |
| -------------------------------------- | ----------------- | ------------------------------------------------------------ |
| <format, build, test, test release, …> | `<exact command>` | <pass, fail: passes, count and first error, or not run: why> |

## Summary

| Rule                                  | High | Medium | Low |
| ------------------------------------- | ---- | ------ | --- |
| P1 Simple control flow, no recursion  | 0    | 0      | 0   |
| P2 Every loop has a limit             | 0    | 0      | 0   |
| P3 No allocation after setup          | 0    | 0      | 0   |
| P4 Functions of 60 lines or fewer     | 0    | 0      | 0   |
| P5 Assertions                         | 0    | 0      | 0   |
| P6 Smallest scope, no mutable globals | 0    | 0      | 0   |
| P7 Handle every error                 | 0    | 0      | 0   |
| P8 No metaprogramming                 | 0    | 0      | 0   |
| P9 One level of indirection           | 0    | 0      | 0   |
| P10 Zero warnings, every check        | 0    | 0      | 0   |
| **Total**                             | 0    | 0      | 0   |

## Findings

### P<n> <rule name>

- [<severity>] <path>:<line>: <problem>. <fix>.

## Exceptions

| Rule | Place         | Reason              | Sound?                       |
| ---- | ------------- | ------------------- | ---------------------------- |
| P<n> | <path>:<line> | <reason as written> | <yes, partly: why, no: why> |

## Fix first

1. <the change that removes the most high-severity risk, in one sentence, naming the files>
2. ...
```

With `--advice`, add a `## Suggestions` section after `## Exceptions`, one line per finding, `- S: <path>:<line>: <problem>. <fix>.`, at most 15.
