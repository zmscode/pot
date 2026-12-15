# TypeScript

Config: `config/typescript/` (merge `tsconfig.json` flags, copy `.oxlintrc.json`). Exception comment: `// P<n> exception: <what> MAY <do>, because <why>. <It> MUST <stay true>.` (`rules.md`).

## Check

```bash
npx tsc --noEmit
npx oxlint --type-aware
npx oxfmt --check
node --expose-gc --throw-deprecation --test
python3 <pot>/check_exceptions.py .
```

Use the project's own `test` script if it has one. An unhandled rejection must fail the tests. Optional: Stryker (mutation), fast-check (property/fuzz).

## Rules

**P1.** No recursion, including through callbacks or objects of functions. A recursive type is fine; walking it recursively is not. `JSON.parse`/`JSON.stringify` recurse: bound the depth of untrusted input.
Check: review.

**P2.** The endless forms are `while (true)`, `for (;;)`: P2 exception. Every `setInterval` has its `clearInterval`, owned by the same object. Take at most a limit from generators and `for await` streams; give streams a `highWaterMark`. No `Promise.all` over input-sized arrays: run a fixed pool.
Check: review.

**P3.** Create each collection in setup (constructors, `init`, `create`, `setup`, `build`) with its bound; check `length` before each `push`. Prefer typed arrays (`Uint8Array`), which can't grow. `subarray` a preallocated buffer; `join` once rather than `+=` in a loop. `config/typescript/no_alloc.test.ts`, run under `--expose-gc`, proves hot paths hold no new heap after setup.
Check: review; the heap test.

**P4.** Check: review (60 lines); oxlint `max-lines-per-function` if enabled.

**P5.** `assert` from `node:assert`, or your own `asserts condition` function that throws. `console.assert` only logs: not an assertion. Prefer types that remove the need: string-literal unions, classes that validate in the constructor with `readonly` fields.
Check: review.

**P6.** No `var`, no shadowing, no mutable module-level state.
Check: oxlint `no-var`, `no-shadow`.

**P7.** No empty `catch`, no `.catch(() => {})`. Every promise is awaited, returned, or handed to something that handles rejection. Throw `Error` subclasses, never strings; wrap with `{ cause }`. `catch (error)` is `unknown`: narrow with `instanceof`, rethrow the rest. Exhaustive `switch` on unions.
Check: oxlint `no-floating-promises`, `no-misused-promises`, `only-throw-error`, `prefer-promise-reject-errors`, `switch-exhaustiveness-check`; tsc `noFallthroughCasesInSwitch`.

**P8.** No `eval`, `new Function`, `with`, string `setTimeout`. No `Proxy`, `Reflect` writes, prototype changes, computed `import()`/`require`. Computed writes on plain objects: use a `Map`. No monkeypatching. Framework-required decorators are fine; your own stay one level deep.
Check: oxlint `no-eval`, `no-implied-eval`, `no-proto`, `no-extend-native`; review.

**P9.** No `any` (explicit or implicit), no `as unknown as T`, no non-null `!`. `as const` is fine. No object/`Map` from key to function: `switch` over a discriminated union, exhaustive through `never`. Link objects by index, not reference cycles.
Check: tsc `strict`, `noUncheckedIndexedAccess`; oxlint `no-explicit-any`, `no-non-null-assertion`, `no-unsafe-*`.

**P10.** tsc, oxlint, oxfmt and tests all clean. Every exported function is called by a test.
Check: the commands above.

## Notes

- `Math.random` can't be seeded: use a small seeded generator for model tests and print the seed.
- In plain `.js` files the `no-unsafe-*` rules flag nearly everything; the config turns them off there and leaves types to `checkJs`.
