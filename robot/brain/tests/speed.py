"""How the speed tests measure (round 4, fix round 6, W6.2).

A test with a time limit measures the best of 15 runs of the code under test, each timed with the processor time
of this thread (time.thread_time), with the garbage collector paused. On a busy machine another process can take
the processor away in the middle of a run; wall-clock time then counts that wait, thread time does not. One slow
run on a busy machine says nothing about the code. The limits themselves are unchanged."""
import gc
import time

RUNS = 15


def best_ms(fn, *args, runs: int = RUNS, before=None) -> float:
    """The fastest of `runs` runs of fn(*args), in ms of this thread's processor time. before() runs untimed
    ahead of each run (to clear a cache)."""
    best = float("inf")
    was = gc.isenabled()
    gc.disable()
    try:
        for _ in range(runs):
            if before is not None:
                before()
            t0 = time.thread_time()
            fn(*args)
            best = min(best, (time.thread_time() - t0) * 1000.0)
    finally:
        if was:
            gc.enable()
    return best
