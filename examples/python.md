# Python examples

One pair per rule where code shows it. P4 (length) and P10 (warnings) live in config.

## P1. No recursion

```python
# No: depth is unbounded.
def total(node: Node) -> int:
    return node.value + sum(total(child) for child in node.children)


# Yes: an explicit stack with a fixed bound.
DEPTH_MAX = 64


def total(root: Node) -> int:
    stack: list[Node] = [root]
    result = 0
    while stack:
        node = stack.pop()
        result += node.value
        if len(stack) + len(node.children) > DEPTH_MAX:
            raise TreeTooDeepError(DEPTH_MAX)
        stack.extend(node.children)
    return result
```

## P2. Bounded loops and queues

```python
# No
while not try_connect():
    pass
queue: asyncio.Queue[Job] = asyncio.Queue()

# Yes
CONNECT_ATTEMPTS_MAX = 5
QUEUE_DEPTH_MAX = 256


def connect() -> int:
    for attempt in range(CONNECT_ATTEMPTS_MAX):
        if try_connect():
            return attempt
    raise ConnectGaveUpError(CONNECT_ATTEMPTS_MAX)


queue: asyncio.Queue[Job] = asyncio.Queue(maxsize=QUEUE_DEPTH_MAX)
lines = itertools.islice(read_lines(stream), LINES_MAX)
```

## P3. Grow only in setup

```python
# No: grows without limit on the hot path.
class Log:
    def __init__(self) -> None:
        self.entries: list[Entry] = []

    def add(self, entry: Entry) -> None:
        self.entries.append(entry)


# Yes: bounded at setup; at the limit, an error.
class Log:
    def __init__(self, entries_max: int) -> None:
        assert entries_max > 0
        self.entries_max = entries_max
        self.entries: list[Entry] = []

    def add(self, entry: Entry) -> None:
        if len(self.entries) == self.entries_max:
            raise LogFullError(self.entries_max)
        self.entries.append(entry)
```

## P5. Assertions

```python
# No: filler.
count = len(items)
assert count >= 0


# Yes: split, real, and an implication as a one-line if.
def take(self, count: int) -> list[Item]:
    assert count > 0
    assert count <= len(self.items)
    if self.is_leader:
        assert self.term > 0
    return self.items[-count:]


assert QUEUE_DEPTH_MAX <= BUFFER_COUNT  # module level, next to the constants


# Bad input is an error, not an assertion.
def parse_port(text: str) -> int:
    port = int(text)
    if not 0 < port < 65536:
        raise InvalidPortError(text)
    return port


# Better: a type that can't hold a bad value.
@dataclass(frozen=True)
class Port:
    value: int

    def __post_init__(self) -> None:
        if not 0 < self.value < 65536:
            raise InvalidPortError(self.value)
```

## P6. Smallest scope

```python
# No
_requests = 0

def handle() -> None:
    global _requests
    _requests += 1

def add(item: Item, into: list[Item] = []) -> None: ...

# Yes
class Server:
    def __init__(self) -> None:
        self.requests_count = 0

def add(item: Item, into: list[Item]) -> None: ...
```

## P7. Handle every error

```python
# No
try:
    store.save(record)
except:
    pass

# Yes: one base error per module, narrow catches, work that can fail before state changes.
class StoreError(Exception): ...
class StoreFullError(StoreError): ...


def save(self, record: Record) -> None:
    """Save a record. Raises StoreFullError at capacity."""
    encoded = encode(record)          # may raise: nothing changed yet
    if len(self.records) == self.records_max:
        raise StoreFullError(self.records_max)
    self.records.append(encoded)      # state changes last
```

## P8. No metaprogramming

```python
# No
handler = getattr(self, f"handle_{kind}")
setattr(config, name, value)
module = importlib.import_module(name)

# Yes
match kind:
    case Kind.GET:
        handle_get()
    case Kind.PUT:
        handle_put()
config.timeout_ms = value
```

## P9. Dispatch with an enum, not a dict of functions

```python
# No
HANDLERS: dict[str, Callable[[Request], Response]] = {"get": get, "put": put}
def handle(request: Any) -> Any:
    return HANDLERS[request.kind](request)

# Yes
class Kind(enum.Enum):
    GET = "get"
    PUT = "put"


def handle(request: Request) -> Response:
    match request.kind:
        case Kind.GET:
            return get(request)
        case Kind.PUT:
            return put(request)
        case _ as unreachable:
            assert_never(unreachable)
```
