# peterson-mutual-exclusion

Peterson's algorithm - built entirely from scratch - provides
mutual exclusion between exactly two threads using only two
ordinary shared variables (a per-thread "interested" flag and a
single "turn" variable), with no atomic compare-and-swap, no
hardware fence instruction, and no lock object from the standard
library. It's the classical 1981 algorithm, included here for what
it demonstrates about synchronization built from plain reads and
writes rather than for production use (see Known limitations).

## Decisions worth knowing

- **Each thread sets its own "interested" flag *before* handing the
  turn to the other thread, never the reverse**: this order is what
  lets a thread announce "I want in" as an observable fact before
  offering priority - reversed, a thread could receive the turn
  while the first thread's interest wasn't visible yet, letting
  both threads into the critical section together.
- **The waiting loop checks *both* "the other thread is interested"
  *and* "it is the other thread's turn"**, not just one: checking
  only interest gives no tiebreaker when both want in; checking
  only turn would make a thread wait even when the other thread
  isn't currently contending at all. Both together capture exactly
  "the other thread wants to go AND currently has priority."
- **Releasing only clears this thread's own interest flag**: that's
  precisely the condition the other thread's waiting loop is
  checking, so nothing else needs to change for the handoff to
  complete.

## Usage

```python
from peterson_mutual_exclusion import PetersonLock

lock = PetersonLock()

def worker(thread_id):  # must be 0 or 1
    lock.acquire(thread_id)
    try:
        ...  # critical section
    finally:
        lock.release(thread_id)
```

## Tests

`pytest` (4 tests, using real `threading.Thread` objects) plus an
end-to-end demo of two threads appending to a shared log.

- `test_two_threads_incrementing_an_unprotected_counter_lose_no_updates`
  is the strongest available correctness check: two threads race to
  read-modify-write a shared counter (not an atomic operation) 20,000
  times each - without working mutual exclusion, lost updates are
  essentially guaranteed under this contention, while with it the
  final count must be exactly twice the iteration count.

## Known limitations

- Works for exactly two threads (ids 0 and 1), not an arbitrary
  number - Peterson's algorithm itself is inherently two-party; a
  generalization (the filter/tournament algorithm) would be a
  different data structure.
- This is a textbook demonstration of lock-free mutual exclusion
  via shared memory, not a production synchronization primitive:
  it busy-waits (spins) rather than blocking the OS thread, and on
  real multi-core hardware without a language runtime serializing
  access (unlike CPython's GIL, which happens to make this work
  correctly here), a true Peterson implementation also needs
  explicit memory fences that plain Python reads/writes don't model.
