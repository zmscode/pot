# Swift

Config: `config/swift/` (copy `.swift-format`; add the build flags to `Package.swift` or the Xcode target). Exception comment: `// P<n> exception: <reason>`.

## Check

```bash
swift format lint --strict --recursive .
swift build -Xswiftc -swift-version -Xswiftc 6 -Xswiftc -strict-memory-safety -Xswiftc -warnings-as-errors
swift test
swift test -c release
```

Xcode project with no package: `xcodebuild test` with `SWIFT_VERSION=6`, `SWIFT_TREAT_WARNINGS_AS_ERRORS=YES`, `OTHER_SWIFT_FLAGS=-strict-memory-safety`.

## Rules

**P1.** No recursion, including through closures and protocol methods. An `indirect enum` is fine; walking it recursively is not.
Check: review.

**P2.** The endless forms are `while true` and `repeat { } while true`: P2 exception. Every `Timer` is invalidated by its owner. Every `AsyncStream` has a bounded buffer (`.bufferingNewest(n)`) and is cancelled with its owner. No task group that adds one task per input element.
Check: review.

**P3.** Create collections in setup (`init`, `make`, `build`, `setUp`) with `reserveCapacity(max)`; check `count` before each `append` and throw at the limit. A test measuring `malloc_zone_statistics` proves hot paths don't grow the heap. SwiftUI view files are exempt; keep hot paths out of them.
Check: review; the heap test.

**P4.** Check: review (60 lines).

**P5.** `precondition`/`preconditionFailure` stay in release; `assert`/`assertionFailure` don't. Prefer `precondition` for what must hold in production. `guard ... else { preconditionFailure("...") }` counts. A view's `body` needs no assertions. Prefer enums over `String`, structs that validate in `init` with `let` properties.
Check: review.

**P6.** No mutable globals; Swift 6 flags them.
Check: strict concurrency (`MutableGlobalVariable`).

**P7.** No `try!`, `as!`, force unwrap `!`, or implicitly unwrapped `T!`. No empty `catch`, no `try?` whose `nil` nobody checks. Each module declares an `enum` of errors; use typed `throws(MyError)` where it fits.
Check: swift-format `NeverForceUnwrap`, `NeverUseForceTry`, `NeverUseImplicitlyUnwrappedOptionals`.

**P8.** Apple's macros, result builders and property wrappers (`@Observable`, `@State`, `@ViewBuilder`, `#Preview`) are the platform: fine. Ones the project defines need a P8 exception. No `@dynamicMemberLookup`, `@dynamicCallable`, `Mirror` for logic, or Objective-C runtime dispatch (`perform(_:)`, `NSSelectorFromString`).
Check: review.

**P9.** No `Unsafe*Pointer`, `unsafeBitCast`, `Unmanaged` without a P9 exception; `-strict-memory-safety` marks each. No `AnyView`. No dictionary from key to closure: `switch` over an enum. Event-handler closures (`Button { }`, `.task`) are fine; a closure stored on a model type is not. Prefer `some P` to `any P`.
Check: `-strict-memory-safety`; review.

**P10.** Swift 6 language mode, strict memory safety, warnings as errors, `swift format lint` clean, tests pass in debug and release.
Check: the commands above.

## Notes

- `SystemRandomNumberGenerator` can't be seeded: use a small seeded generator for model tests and print the seed.
- Data races are Swift 6 compile errors; don't silence them with `@preconcurrency` or `nonisolated(unsafe)` without a P6 exception.
