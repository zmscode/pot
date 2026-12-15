# Python

Config: `config/python/pyproject.toml` (merge into the project's). Exception comment: `# P<n> exception: <what> MAY <do>, because <why>. <It> MUST <stay true>.` (`rules.md`).

## Check

```bash
ruff format --check
ruff check
mypy --strict
python -X dev -W error -m pytest
python3 <pot>/check_exceptions.py .
```

Never run with `python -O`: it strips `assert`. Optional: `mutmut` (mutation), `hypothesis` or `atheris` (fuzz).

## Rules

**P1.** No recursion, including through callbacks or `functools.partial`. A recursive type is fine; walking it recursively is not. `sys.setrecursionlimit` is never the fix.
Check: review.

**P2.** The endless form is `while True` (P2 exception). Bound endless iterators (`itertools.count`, `cycle`, `repeat`, generators) with `itertools.islice(it, LIMIT)`. Queues get a size: `queue.Queue(maxsize=N)`, `asyncio.Queue(maxsize=N)`, `deque(maxlen=N)`; `maxsize=0` is no bound. Fixed worker pools: `ThreadPoolExecutor(max_workers=N)`.
Check: review.

**P3.** Create each collection in setup (`__init__`, `new`, `init`, `setup`, `build`) with its bound; check `len` before each `append` and raise at the limit. Reuse `bytearray`/`memoryview`; `"".join(parts)` once, not `+=` in a loop. `config/python/test_no_alloc.py` proves hot paths hold no new memory after setup.
Check: review; the `tracemalloc` test.

**P4.** Check: Ruff `PLR0915` (too many statements) plus review at 60 lines.

**P5.** `assert` is the assertion. Implications are an `if` holding an `assert`: `if is_leader:` then `assert term > 0`. Assert constant relationships at module level. Prefer types that remove the need: `enum.Enum` over int codes, frozen dataclasses that validate in `__post_init__`.
Check: review.

**P6.** No `global`/`nonlocal` writes, no mutable default arguments, no mutable class attributes.
Check: Ruff `PLW0602`, `PLW0603`, `B006`, `B008`, `B023`, `RUF012`.

**P7.** No bare `except:`, no `except` whose body is only `pass`. `except Exception` only at a top-level boundary that logs and re-raises or exits. Each module defines one base error and subclasses; public functions document what they raise. Catch the narrowest exception around the fewest lines. Never catch `AssertionError` to keep going.
Check: Ruff `E722`, `BLE`, `S110`, `S112`, `B012`, `B904`.

**P8.** No `eval`, `exec`, `compile`, `__import__`, computed `importlib.import_module`. No metaclasses, no attribute-inventing `__getattr__`, no writes to `globals()`/`locals()`, no computed `getattr`/`setattr`. No monkeypatching; tests use dependency injection or `mock.patch` in a `with`. Stdlib decorators (`dataclass`, `property`, `cache`) are fine; your own stay one level deep.
Check: Ruff `S102`, `S307`, `S301`, `S506`; review.

**P9.** No `typing.Any`, explicit or implicit. Use `object` with a check, a `Protocol`, or a union. No `dict` from key to callable: `match` over an `Enum` with `assert_never`. Link objects by index into a list, not reference cycles.
Check: mypy `--strict`, Ruff `ANN`, `ANN401`.

**P10.** Ruff, `ruff format`, `mypy --strict` and the tests under `-X dev -W error` all clean. Every public function is called by a test.
Check: the commands above.

## Notes

- Seed model tests with `random.Random(seed)` and print the seed.
- Tests may skip annotations and use `print` (see the per-file ignores in config).
