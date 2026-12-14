# Zig examples

One pair per rule where code shows it. P4 (length) and P10 (warnings) need no example. Check APIs against `zig version`: std moves between releases.

## P1. No recursion

```zig
// No: depth is unbounded.
fn sum(node: *const Node) u64 {
    var total = node.value;
    for (node.children) |child| total += sum(child);
    return total;
}

// Yes: an explicit stack with a fixed bound.
const depth_max = 64;

fn sum(root: *const Node) error{ TooDeep, Overflow }!u64 {
    var stack: [depth_max]*const Node = undefined;
    var stack_count: usize = 1;
    stack[0] = root;
    var total: u64 = 0;
    while (stack_count > 0) {
        stack_count -= 1;
        const node = stack[stack_count];
        total = std.math.add(u64, total, node.value) catch return error.Overflow;
        for (node.children) |child| {
            if (stack_count == depth_max) return error.TooDeep;
            stack[stack_count] = child;
            stack_count += 1;
        }
    }
    return total;
}
```

## P2. Bounded loops

```zig
// No
while (true) {
    if (try tryConnect()) break;
}

// Yes
const connect_attempts_max = 5;

fn connect() error{GaveUp}!u32 {
    for (0..connect_attempts_max) |attempt| {
        if (tryConnect()) return @intCast(attempt);
    }
    return error.GaveUp;
}
```

## P3. Allocate in setup only

```zig
// No: allocates on the hot path, from an allocator grabbed on the spot.
fn push(queue: *Queue, item: Item) !void {
    try queue.items.append(std.heap.page_allocator, item);
}

// Yes: capacity reserved in init; push never allocates.
const Queue = struct {
    items: std.ArrayList(Item),

    pub fn init(gpa: std.mem.Allocator, items_max: u32) error{OutOfMemory}!Queue {
        return .{ .items = try .initCapacity(gpa, items_max) };
    }

    pub fn deinit(queue: *Queue, gpa: std.mem.Allocator) void {
        queue.items.deinit(gpa);
    }

    pub fn push(queue: *Queue, item: Item) error{QueueFull}!void {
        if (queue.items.items.len == queue.items.capacity) return error.QueueFull;
        queue.items.appendAssumeCapacity(item);
    }
};
```

## P5. Assertions

```zig
const assert = std.debug.assert;

// No: filler, `len` is unsigned.
assert(items.len >= 0);

// Yes: split, real, and an implication as a one-line if.
fn take(queue: *Queue, count: u32) []const Item {
    assert(count > 0);
    assert(count <= queue.items.items.len);
    if (queue.is_leader) assert(queue.term > 0);
    const start = queue.items.items.len - count;
    return queue.items.items[start..];
}

comptime {
    assert(queue_depth_max <= buffer_count);
}

// Must hold even in ReleaseFast:
if (header.checksum != computed) @panic("checksum mismatch after write");
```

## P6. Smallest scope

```zig
// No: container-level mutable state.
var requests_count: u64 = 0;

// Yes
const Server = struct {
    requests_count: u64 = 0,
};
```

## P7. Handle every error

```zig
// No
const file = openConfig() catch unreachable;
file.sync() catch {};
pub fn load(path: []const u8) !Config { ... }

// Yes: an explicit error set, every error handled or returned.
pub fn load(path: []const u8) error{ FileNotFound, InvalidConfig }!Config { ... }

const file = openConfig() catch |err| switch (err) {
    error.FileNotFound => return defaultConfig(),
    error.AccessDenied => return error.InvalidConfig,
};
// Discard with a proof: sync failure is reported by the close below.
file.sync() catch {};
```

## P8. Prefer concrete types to reflection

```zig
// No
fn write(value: anytype) void {
    inline for (@typeInfo(@TypeOf(value)).@"struct".fields) |field| { ... }
}

// Yes
fn writeHeader(header: *const Header) void { ... }
```

## P9. Dispatch with an enum, not function pointers

```zig
// No
const handlers = [_]*const fn (*const Request) Response{ get, put };

// Yes
const Kind = enum { get, put, delete };

fn handle(request: *const Request) Response {
    return switch (request.kind) {
        .get => get(request),
        .put => put(request),
        .delete => delete(request),
    };
}

// Link by index, not pointer.
const Node = struct { value: u64, parent: ?u32 };
```
