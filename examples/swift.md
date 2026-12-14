# Swift examples

One pair per rule where code shows it. P4 (length) and P10 (warnings) live in config.

## P1. No recursion

```swift
// No: depth is unbounded.
func total(_ node: TreeNode) -> Int {
    node.value + node.children.reduce(0) { $0 + total($1) }
}

// Yes: an explicit stack with a fixed bound.
let depthMax = 64

func total(_ root: TreeNode) throws(TreeError) -> Int {
    var stack: [TreeNode] = [root]
    stack.reserveCapacity(depthMax)
    var result = 0
    while let node = stack.popLast() {
        result += node.value
        guard stack.count + node.children.count <= depthMax else { throw .tooDeep }
        stack.append(contentsOf: node.children)
    }
    return result
}
```

## P2. Bounded loops and streams

```swift
// No
while !(try await tryConnect()) {}
let (events, continuation) = AsyncStream<Event>.makeStream()

// Yes
let connectAttemptsMax = 5
let eventsBufferedMax = 256

func connect() async throws(ConnectError) -> Int {
    for attempt in 0..<connectAttemptsMax {
        if await tryConnect() { return attempt }
    }
    throw .gaveUp
}

let (events, continuation) = AsyncStream<Event>.makeStream(
    bufferingPolicy: .bufferingNewest(eventsBufferedMax)
)
```

## P3. Grow only in setup

```swift
// No: grows without limit.
final class Log {
    private var entries: [Entry] = []
    func add(_ entry: Entry) { entries.append(entry) }
}

// Yes: reserved at init; at the limit, an error.
final class Log {
    private let entriesMax: Int
    private var entries: [Entry] = []

    init(entriesMax: Int) {
        precondition(entriesMax > 0)
        self.entriesMax = entriesMax
        entries.reserveCapacity(entriesMax)
    }

    func add(_ entry: Entry) throws(LogError) {
        guard entries.count < entriesMax else { throw .full }
        entries.append(entry)
    }
}
```

## P5. Assertions

```swift
// No: filler, and stripped from release builds.
assert(items.count >= 0)

// Yes: kept in release, split, an implication as a one-line if.
func take(_ count: Int) -> ArraySlice<Item> {
    precondition(count > 0)
    precondition(count <= items.count)
    if isLeader { precondition(term > 0) }
    return items.suffix(count)
}

// Better: a type that can't hold a bad value.
struct Port {
    let value: UInt16
    init?(_ value: Int) {
        guard (1...65535).contains(value) else { return nil }
        self.value = UInt16(value)
    }
}
```

## P6. Smallest scope

```swift
// No
var requestsCount = 0

// Yes
@MainActor final class Server {
    private(set) var requestsCount = 0
}
```

## P7. Handle every error

```swift
// No
let data = try! Data(contentsOf: url)
let user = response.user!
_ = try? store.save(record)

// Yes
enum StoreError: Error { case full, write(underlying: any Error) }

guard let user = response.user else { throw ResponseError.missingUser }
do {
    try store.save(record)
} catch StoreError.full {
    try store.evictOldest()
}
```

## P8. Platform macros only

```swift
// No: runtime dispatch by string.
let selector = NSSelectorFromString("handle\(kind)")
target.perform(selector)

// Yes: Apple's macros are fine; dispatch is a switch.
@Observable final class Model { var count = 0 }
```

## P9. Dispatch with an enum; no AnyView

```swift
// No
let handlers: [String: (Request) -> Response] = ["get": get, "put": put]
var body: some View { AnyView(isEditing ? AnyView(Editor()) : AnyView(Viewer())) }

// Yes
enum Kind { case get, put, delete }

func handle(_ request: Request) -> Response {
    switch request.kind {
    case .get: get(request)
    case .put: put(request)
    case .delete: delete(request)
    }
}

var body: some View {
    if isEditing { Editor() } else { Viewer() }
}
```
