import threading
import time

import pytest

from peterson_mutual_exclusion import PetersonLock


class TestPetersonLock:
    def test_two_threads_incrementing_an_unprotected_counter_lose_no_updates(self):
        """The strongest available correctness check: two real
        threads race to read-modify-write a shared, UNPROTECTED
        counter (not an atomic operation) many times each. Without
        working mutual exclusion, lost updates are essentially
        guaranteed under this kind of contention - with it, the
        final count must be exactly 2 * iterations."""
        iterations = 20000
        shared_counter = [0]
        lock = PetersonLock()

        def worker(thread_id):
            for _ in range(iterations):
                lock.acquire(thread_id)
                current = shared_counter[0]
                shared_counter[0] = current + 1
                lock.release(thread_id)

        t0 = threading.Thread(target=worker, args=(0,))
        t1 = threading.Thread(target=worker, args=(1,))
        t0.start()
        t1.start()
        t0.join()
        t1.join()

        assert shared_counter[0] == 2 * iterations

    def test_the_two_threads_are_never_in_the_critical_section_together(self):
        iterations = 5000
        lock = PetersonLock()
        in_critical_section = [False, False]
        violation = [False]

        def worker(thread_id):
            other = 1 - thread_id
            for _ in range(iterations):
                lock.acquire(thread_id)
                in_critical_section[thread_id] = True
                if in_critical_section[other]:
                    violation[0] = True
                in_critical_section[thread_id] = False
                lock.release(thread_id)

        t0 = threading.Thread(target=worker, args=(0,))
        t1 = threading.Thread(target=worker, args=(1,))
        t0.start()
        t1.start()
        t0.join()
        t1.join()

        assert violation[0] is False

    def test_an_invalid_thread_id_raises(self):
        lock = PetersonLock()
        with pytest.raises(ValueError):
            lock.acquire(2)
        with pytest.raises(ValueError):
            lock.release(-1)

    def test_a_timeout_returns_false_instead_of_blocking_forever(self):
        lock = PetersonLock()
        lock.acquire(0)  # thread 0 holds the lock and never releases it

        start = time.monotonic()
        acquired = lock.acquire(1, timeout=0.3)
        elapsed = time.monotonic() - start

        assert acquired is False
        assert elapsed < 2.0
