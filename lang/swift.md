# Swift

Config: `config/swift/` (copy `.swift-format`; add the build flags to `Package.swift` or the Xcode target). Exception comment: `// P<n> exception: <what> MAY <do>, because <why>. <It> MUST <stay true>.` (`rules.md`).

## Check

```bash
swift format lint --strict --recursive .
swift build -Xswiftc -swift-version -Xswiftc 6 -Xswiftc -strict-memory-safety -Xswiftc -warnings-as-errors
swift test
swift test -c release
python3 <pot>/check_exceptions.py .
```

Xcode project with no package: see [Xcode projects](#xcode-projects).

## Rules

**P1.** No recursion, including through closures and protocol methods. An `indirect enum` is fine; walking it recursively is not.
Check: review.

**P2.** The endless forms are `while true` and `repeat { } while true`: P2 exception. Every `Timer` is invalidated by its owner. Every `AsyncStream` has a bounded buffer (`.bufferingNewest(n)`) and is cancelled with its owner. No task group that adds one task per input element.
Check: review.

**P3.** Create collections in setup (`init`, `make`, `build`, `setUp`) with `reserveCapacity(max)`; check `count` before each `append` and throw at the limit. `config/swift/NoAllocTests.swift` proves hot paths don't grow the heap. SwiftUI view files are exempt; keep hot paths out of them.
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

## SwiftUI

Every file is in one of two layers, decided by its imports:

- **Core:** imports no UI framework. Every rule applies. Models, parsing, storage and algorithms live here, ideally in a library target the app depends on, so its tests and heap test need no UI.
- **UI:** imports SwiftUI, AppKit, UIKit or WatchKit. P3 doesn't apply and a view's `body` needs no assertions (P5). Everything else holds.

In the UI layer:

- **Describing a view changes nothing** (P6). A view's `body` has no assignments to state, no `Task { }`, no printing, no calls that change a model: SwiftUI builds it whenever and as often as it likes. State changes happen in event handlers (`Button`, `.onChange`, `.onSubmit`) and in `.task`.
- **Views are small** (P4). State is `private` to the view that owns it (P6); shared services come from `@Environment`, not `.shared`.
- **Async work is owned:** `.task`, not `onAppear` with `Task { }`.
- **Views and their state belong to the main actor.** Work off it is an `actor` or a `Sendable` value passed in. Every `await` lets other code run: re-check state read before it. No `DispatchQueue` in new code.
- **A delay is a guess:** `DispatchQueue.main.asyncAfter` that waits for layout or an animation is a race. Wait for the event.
- **Logic in a UI file** is a type that isn't a view, with real functions: move it to core, where every rule reaches it.

## Xcode projects

For an app with a `.xcodeproj` and no `Package.swift`. A local package inside it still checks on its own with `swift build`/`swift test`.

```bash
xcodebuild build -scheme App -destination 'platform=macOS' CODE_SIGNING_ALLOWED=NO \
	SWIFT_VERSION=6 SWIFT_TREAT_WARNINGS_AS_ERRORS=YES OTHER_SWIFT_FLAGS='$(inherited) -strict-memory-safety'
xcodebuild test -scheme App -destination 'platform=macOS' CODE_SIGNING_ALLOWED=NO
xcodebuild test -scheme App -destination 'platform=macOS' CODE_SIGNING_ALLOWED=NO \
	-configuration Release ENABLE_TESTABILITY=YES
```

- **Prefer setting the flags in the project** (build settings or an `.xcconfig` on the app's own targets). Flags on the command line reach every target the scheme builds, local packages included, so `-warnings-as-errors` can fail a dependency and hide the app's own diagnostics.
- **Tests need a shared scheme** (`xcshareddata/xcschemes`) whose test action lists the test targets. Xcode's automatic schemes have none: `xcodebuild` says the scheme "is not currently configured for the test action". Share one in Xcode.
- **Build for the Mac when the app supports it:** no simulator needed. An app for both iOS and macOS compiles `#if os(iOS)` code only in an iOS build: run a second build with `-destination 'generic/platform=iOS Simulator'`.
- **iOS tests need a bootable simulator:** pick one from `xcrun simctl list devices available` and pass `-destination 'platform=iOS Simulator,name=<device>'`.
- **Signing off** (`CODE_SIGNING_ALLOWED=NO`) keeps the check independent of certificates, but tests that need entitlements (keychain, app groups, iCloud) may fail when they'd pass in Xcode. Run those signed.
- **`-only-testing:Target/Suite/test`** takes exact names, no patterns: list fuzz tests by name to run them alone.
- A `.xcworkspace` (CocoaPods) replaces the project: use `-workspace` instead of `-project`.
