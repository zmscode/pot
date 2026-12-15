//! P3 at run time: fails if a hot path allocates after setup.
//!
//! Copy to `tests/no_alloc.rs`. Each test does its setup, then runs the hot path inside
//! `assert_no_alloc`. Integration tests are their own binary, so this allocator affects
//! only them.
#![expect(
	unsafe_code,
	reason = "P9 exception: this file MAY use `unsafe`, because `GlobalAlloc` is an unsafe trait. \
	The allocator MUST only count calls and forward them unchanged to `System`"
)]

use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;

thread_local! {
	static ALLOCATIONS: Cell<u64> = const { Cell::new(0) };
}

struct CountingAllocator;

// SAFETY: forwards every call to `System` unchanged; only counts allocations.
unsafe impl GlobalAlloc for CountingAllocator {
	unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
		ALLOCATIONS.with(|count| count.set(count.get().saturating_add(1)));
		// SAFETY: the caller upholds `GlobalAlloc::alloc`'s contract.
		unsafe { System.alloc(layout) }
	}

	unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
		// SAFETY: `ptr` came from `System.alloc` above with this `layout`.
		unsafe { System.dealloc(ptr, layout) }
	}

	unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
		ALLOCATIONS.with(|count| count.set(count.get().saturating_add(1)));
		// SAFETY: the caller upholds `GlobalAlloc::realloc`'s contract.
		unsafe { System.realloc(ptr, layout, new_size) }
	}
}

#[global_allocator]
static GLOBAL: CountingAllocator = CountingAllocator;

/// Runs `hot_path` and panics if it allocated on this thread.
fn assert_no_alloc<T>(hot_path: impl FnOnce() -> T) -> T {
	let before = ALLOCATIONS.with(Cell::get);
	let result = hot_path();
	let after = ALLOCATIONS.with(Cell::get);
	assert_eq!(after, before, "hot path allocated {} times", after.saturating_sub(before));
	result
}

#[test]
fn example_hot_path_does_not_allocate() {
	// Setup may allocate.
	let mut buffer: Vec<u32> = Vec::with_capacity(64);
	// The hot path may not.
	assert_no_alloc(|| {
		for value in 0..64 {
			buffer.push(value);
		}
	});
	assert_eq!(buffer.len(), 64);
}
