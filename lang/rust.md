# Rust

Config: `config/rust/` (merge `Cargo.toml.lints` into `Cargo.toml`, copy `clippy.toml`). Exception comment: `// P<n> exception: <what> MAY <do>, because <why>. <It> MUST <stay true>.` (`rules.md`). Waive a lint with `#[expect(clippy::name, reason = "P<n> exception: ... MAY ..., because .... ... MUST ....")]`, never `#[allow]`.

## Check

```bash
cargo fmt --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test
cargo test --profile release-safe
python3 <pot>/check_exceptions.py .
```

Optional, where they fit (say which you dropped): `cargo +nightly miri test` (UB in `unsafe`), `cargo hack check --each-feature` (P8), `cargo deny check`, `cargo mutants`, `cargo fuzz`, `cargo kani`.

## Rules

**P1.** No recursion, direct or through traits or closures. No `catch_unwind`. `panic = "abort"` in every profile. No labelled `break`/`continue` out of more than one loop.
Check: review; `cargo call-stack` on embedded.

**P2.** `while`/`loop` only with a counter checked against a `const`. Bound open iterators with `.take(N)`. Channels are `sync_channel(N)` or bounded, never `channel()`.
Check: review every `loop`; `clippy::infinite_loop`.

**P3.** Allocate in `new`/`init`/`with_capacity`/`setup` only. Steady state: no `Box::new`, `String` growth, `format!`, `to_string`, `collect()` into a new `Vec`, or `clone()` of heap types. Use `Vec::with_capacity` and never exceed it, or `heapless`/`arrayvec`. A test with the allocation guard in `config/rust/no_alloc.rs` proves hot paths don't allocate.
Check: `clippy::large_stack_arrays` (threshold 4096), the guard test, `#![no_std]` without `alloc` on bare metal.

**P4.** Check: `clippy::too_many_lines` at 60 (`clippy.toml`).

**P5.** `assert!` for invariants; `debug_assert!` only for checks too slow to ship. Recoverable input returns `Err`. Newtypes with checked constructors and enums instead of `bool` flags count. Compile-time relationships: `const _: () = assert!(A < B);`.
Check: review; Kani harnesses for critical invariants.

**P6.** No `static mut`. Global state is one documented owner. Private by default; `pub(crate)` before `pub`.
Check: `static_mut_refs`, `unreachable_pub`, `clippy::shadow_unrelated`.

**P7.** No `.unwrap()`/`.expect()` outside tests. No `let _ = fallible();`. Every `match` on an enum names every variant (no `_ =>` on your own enums). Public functions return a specific error enum, not `Box<dyn Error>`. Arithmetic on untrusted values: `checked_*`/`saturating_*`/`wrapping_*`, chosen deliberately.
Check: `unused_must_use`, `clippy::unwrap_used`, `expect_used`, `let_underscore_must_use`, `unused_result_ok`, `map_err_ignore`, `wildcard_enum_match_arm`, `arithmetic_side_effects`.

**P8.** `macro_rules!` only for simple, complete expressions or items. Proc macros only from an allow-list of derives (`serde`, `thiserror`). `build.rs` absent or trivial. Few `#[cfg]` features.
Check: `cargo deny` bans; `cargo hack check --each-feature`.

**P9.** `unsafe_code = "deny"`; `unsafe` only in one audited module (`ffi`, `hal`) behind a safe API, each block with `// SAFETY:` and one unsafe op. Minimize `dyn Trait`, `fn` pointers, `Box<dyn Fn>`: they hide the call graph. Avoid `Rc<RefCell<_>>`. No `as` casts: use `From`/`TryFrom`.
Check: `unsafe_code`, `clippy::undocumented_unsafe_blocks`, `multiple_unsafe_ops_per_block`, `as_conversions`, `borrowed_box`, `redundant_allocation`.

**P10.** Clippy `all` + `pedantic` + the restriction lints in config, all clean. Tests pass in `dev` and `release-safe` (release with `overflow-checks` and `debug-assertions` on).
Check: the commands above.

## Notes

- `[lints]` needs Rust 1.74+. In a workspace, put lints under `[workspace.lints.*]` and add `[lints] workspace = true` to each member.
- `missing_panics_doc`, `missing_errors_doc`, `must_use_candidate`, `module_name_repetitions` are pedantic lints that fight these rules: allowed in config.
