"""Peterson's algorithm - built from scratch - provides mutual
exclusion between exactly two threads using only two ordinary
shared variables (a per-thread "interested" flag and a single
"turn" variable), with no atomic compare-and-swap, no hardware
fence instruction, and no lock object from the standard library.
It is the classical 1981 algorithm, included here for what it
demonstrates about synchronization built from plain reads and
writes rather than for production use (see Known limitations).

## Why each thread sets its own "interested" flag *before*
announcing that it is the other thread's turn, rather than the
other way around

The two statements together are what let a thread "offer priority"
to its rival while still being able to detect whether the rival
even wants to enter: setting your own flag first establishes "I
want in" as a fact the other thread can observe, and only then
handing over `turn` establishes "but you can go first if you also
want in." If the order were reversed - granting the turn before
declaring interest - a thread could set `turn` to the other thread's
id, have the other thread check and find itself with the turn but
*not yet marked as interested by the first thread*, race ahead, and
the two could end up in the critical section together. Setting
interest first is what guarantees that by the time `turn` is
examined, the full, consistent precondition for the waiting loop is
in place.

## Why the waiting condition checks *both* "the other thread is
interested" *and* "it is the other thread's turn", not just one

Checking only "the other thread is interested" would make a thread
wait even when it is clearly its own turn to go (for example, both
threads could be interested in alternating rounds, and relying on
interest alone would give no tiebreaker, risking either deadlock or
unfairness). Checking only "it is the other thread's turn" would let
a thread barge into the critical section whenever the shared `turn`
variable happens to favor it, even if the other thread isn't
currently trying to enter at all, incorrectly treating "I formally
have priority" as "the other thread is right now contending with me."
Requiring both at once is what correctly captures "the other thread
actually wants to go, AND it has priority over me right now" - the
only situation where this thread must actually wait.

## Why releasing the critical section only needs to clear this
thread's own "interested" flag, and nothing else

Mutual exclusion and the waiting condition are both expressed purely
in terms of each thread's own interest flag and the shared `turn`
variable; a thread blocked in its waiting loop is specifically
checking the *other* thread's interest flag. Clearing your own flag
makes that exact condition in the other thread's loop immediately
evaluate to false (since "the other thread is interested" is now
false from its point of view), letting it proceed - no other shared
state needs to change for the handoff to complete.
"""

from __future__ import annotations

import threading
import time

__all__ = ["PetersonLock"]


class PetersonLock:
    """A mutual-exclusion lock for exactly two threads, identified
    by the ids 0 and 1, built from Peterson's 1981 algorithm."""

    def __init__(self):
        self._interested = [False, False]
        self._turn = 0

    def acquire(self, thread_id, timeout=None):
        """Blocks until the calling thread (0 or 1) may safely
        enter the critical section. `timeout` is a soft safety
        valve for tests; the algorithm itself has no timeout
        concept. Returns True once acquired, or False if the
        timeout elapsed first."""
        if thread_id not in (0, 1):
            raise ValueError("thread_id must be 0 or 1")

        other = 1 - thread_id
        self._interested[thread_id] = True
        self._turn = other

        start = time.monotonic()
        while self._interested[other] and self._turn == other:
            if timeout is not None and time.monotonic() - start > timeout:
                self._interested[thread_id] = False
                return False
        return True

    def release(self, thread_id):
        if thread_id not in (0, 1):
            raise ValueError("thread_id must be 0 or 1")
        self._interested[thread_id] = False
