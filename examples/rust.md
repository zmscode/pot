# Rust examples

One pair per rule where code shows it. P4 (length) and P10 (warnings) live in config.

## P1. No recursion

```rust
// No: depth is unbounded.
fn sum(node: &Node) -> u64 {
	node.value + node.children.iter().map(sum).sum::<u64>()
}

// Yes: an explicit stack with a fixed bound.
const DEPTH_MAX: usize = 64;

fn sum(root: &Node) -> Result<u64, TreeError> {
	let mut stack: arrayvec::ArrayVec<&Node, DEPTH_MAX> = arrayvec::ArrayVec::new();
	stack.push(root);
	let mut total: u64 = 0;
	while let Some(node) = stack.pop() {
		total = total.checked_add(node.value).ok_or(TreeError::Overflow)?;
		for child in &node.children {
			stack.try_push(child).map_err(|_| TreeError::TooDeep)?;
		}
	}
	Ok(total)
}
```

## P2. Bounded loops and queues

```rust
// No: spins forever if the peer never answers; the channel grows without limit.
loop {
	if try_connect()? { break; }
}
let (sender, receiver) = std::sync::mpsc::channel();

// Yes: a named bound, and running out of it is an error.
const CONNECT_ATTEMPTS_MAX: u32 = 5;
const QUEUE_DEPTH_MAX: usize = 256;

fn connect() -> Result<u32, ConnectError> {
	for attempt in 0..CONNECT_ATTEMPTS_MAX {
		if try_connect()? { return Ok(attempt); }
	}
	Err(ConnectError::GaveUp)
}

let (sender, receiver) = std::sync::mpsc::sync_channel(QUEUE_DEPTH_MAX);
```

## P3. Allocate in setup only

```rust
// No: allocates on every call.
fn encode(&self, message: &Message) -> Vec<u8> {
	let mut out = Vec::new();
	out.extend_from_slice(&message.header());
	out
}

// Yes: the buffer is reserved once; the hot path writes into it.
pub struct Encoder { buffer: Vec<u8> }

impl Encoder {
	pub fn new(message_size_max: usize) -> Self {
		Self { buffer: Vec::with_capacity(message_size_max) }
	}

	pub fn encode(&mut self, message: &Message) -> Result<&[u8], EncodeError> {
		let header = message.header();
		if header.len() > self.buffer.capacity() { return Err(EncodeError::TooLarge); }
		self.buffer.clear();
		self.buffer.extend_from_slice(&header); // within capacity: no allocation
		Ok(&self.buffer)
	}
}
```

## P5. Assertions

```rust
// No: filler. `len` is usize; this can't fail.
assert!(items.len() >= 0);

// Yes: what must be true on entry and exit, split so a failure names the cause.
fn take(&mut self, count: usize) -> &[Item] {
	assert!(count > 0);
	assert!(count <= self.items.len());
	let start = self.items.len() - count;
	let taken = &self.items[start..];
	assert_eq!(taken.len(), count);
	taken
}

// Relationships between constants, checked at compile time.
const _: () = assert!(QUEUE_DEPTH_MAX <= BUFFER_COUNT);

// Bad input is an error, not an assertion.
fn parse_port(text: &str) -> Result<u16, ParseError> {
	text.parse().map_err(ParseError::Port)
}
```

## P6. Smallest scope

```rust
// No: global mutable state.
static mut REQUESTS: u64 = 0;

// Yes: the owner holds it and passes it in.
pub struct Server { requests_count: u64 }
```

## P7. Handle every error

```rust
// No
let config = std::fs::read_to_string(path).unwrap();
let _ = file.sync_all();
match state { State::Ready => start(), _ => {} }

// Yes
let config = std::fs::read_to_string(path).map_err(ConfigError::Read)?;
file.sync_all().map_err(StoreError::Sync)?;
match state {
	State::Ready => start(),
	State::Starting | State::Stopped => {} // nothing to do until Ready
}
```

## P8. Simple macros only

```rust
// No: a macro that hides control flow.
macro_rules! try_or_log { ($e:expr) => { match $e { Ok(v) => v, Err(e) => { log(e); return; } } } }

// Yes: plain code; derives from an allow-list.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode { Read, Write }
```

## P9. Dispatch with an enum, not function pointers

```rust
// No: the call graph is hidden.
let handlers: HashMap<&str, Box<dyn Fn(&Request) -> Response>> = /* ... */;
handlers[request.kind](request)

// Yes: exhaustive and visible.
enum Kind { Get, Put, Delete }

fn handle(request: &Request) -> Response {
	match request.kind {
		Kind::Get => get(request),
		Kind::Put => put(request),
		Kind::Delete => delete(request),
	}
}

// Link by index, not Rc<RefCell<_>>.
struct Node { value: u64, parent: Option<u32> } // index into `nodes`
```
