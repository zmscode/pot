# TypeScript examples

One pair per rule where code shows it. P4 (length) and P10 (warnings) live in config.

## P1. No recursion

```ts
// No: depth is unbounded.
function total(node: TreeNode): number {
	return node.value + node.children.reduce((sum, child) => sum + total(child), 0);
}

// Yes: an explicit stack with a fixed bound.
const DEPTH_MAX = 64;

function total(root: TreeNode): number {
	const stack: TreeNode[] = [root];
	let result = 0;
	for (let node = stack.pop(); node !== undefined; node = stack.pop()) {
		result += node.value;
		if (stack.length + node.children.length > DEPTH_MAX) {
			throw new TreeTooDeepError(DEPTH_MAX);
		}
		stack.push(...node.children);
	}
	return result;
}
```

## P2. Bounded loops and concurrency

```ts
// No
while (!(await tryConnect())) {}
await Promise.all(urls.map(fetchOne)); // as many requests as input has URLs

// Yes
const CONNECT_ATTEMPTS_MAX = 5;
const FETCHES_CONCURRENT_MAX = 8;

async function connect(): Promise<number> {
	for (let attempt = 0; attempt < CONNECT_ATTEMPTS_MAX; attempt += 1) {
		if (await tryConnect()) return attempt;
	}
	throw new ConnectGaveUpError(CONNECT_ATTEMPTS_MAX);
}

async function fetchAll(urls: readonly string[]): Promise<void> {
	for (let start = 0; start < urls.length; start += FETCHES_CONCURRENT_MAX) {
		await Promise.all(urls.slice(start, start + FETCHES_CONCURRENT_MAX).map(fetchOne));
	}
}
```

## P3. Grow only in setup

```ts
// No: a new buffer per message.
function encode(message: Message): Uint8Array {
	return new TextEncoder().encode(JSON.stringify(message));
}

// Yes: one buffer, reserved at construction.
class Encoder {
	readonly #buffer: Uint8Array;
	readonly #encoder = new TextEncoder();

	constructor(messageSizeMax: number) {
		assert(messageSizeMax > 0);
		this.#buffer = new Uint8Array(messageSizeMax);
	}

	encode(text: string): Uint8Array {
		const { written, read } = this.#encoder.encodeInto(text, this.#buffer);
		if (read !== text.length) throw new MessageTooLargeError(this.#buffer.length);
		return this.#buffer.subarray(0, written);
	}
}
```

## P5. Assertions

```ts
import assert from "node:assert";

// No: only logs.
console.assert(count > 0);

// Yes: split, real, an implication as a one-line if.
function take(queue: Queue, count: number): readonly Item[] {
	assert(Number.isInteger(count));
	assert(count > 0);
	assert(count <= queue.items.length);
	if (queue.isLeader) assert(queue.term > 0);
	return queue.items.slice(-count);
}

assert(QUEUE_DEPTH_MAX <= BUFFER_COUNT); // at load, next to the constants

// Better: a type that can't hold a bad value.
type Mode = "read" | "write";
```

## P6. Smallest scope

```ts
// No
let requests = 0;
export function handle(): void {
	requests += 1;
}

// Yes
export class Server {
	#requestsCount = 0;
	handle(): void {
		this.#requestsCount += 1;
	}
}
```

## P7. Handle every error

```ts
// No
try {
	await store.save(record);
} catch {}
store.flush(); // floating promise
throw "store full";

// Yes
class StoreError extends Error {}
class StoreFullError extends StoreError {}

try {
	await store.save(record);
} catch (error: unknown) {
	if (error instanceof StoreFullError) return evictOldest();
	throw new StoreError("save failed", { cause: error });
}
await store.flush();
```

## P8. No metaprogramming

```ts
// No
const handler = (this as Record<string, () => void>)[`handle${kind}`];
config[name] = value;
const plugin = await import(pluginPath);

// Yes
const settings = new Map<SettingName, string>();
settings.set(name, value);
```

## P9. Dispatch with a union, not a map of functions

```ts
// No
const handlers: Record<string, (request: any) => any> = { get, put };
handlers[request.kind]!(request);

// Yes: exhaustive, checked by tsc.
type Request = { kind: "get"; key: string } | { kind: "put"; key: string; value: string };

function handle(request: Request): Response {
	switch (request.kind) {
		case "get":
			return get(request.key);
		case "put":
			return put(request.key, request.value);
		default: {
			const unreachable: never = request;
			throw new Error(`unknown request: ${String(unreachable)}`);
		}
	}
}
```
