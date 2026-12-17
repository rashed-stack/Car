"""HB-HELPER probe (not a bundle test). Does a reader in another process ever see the check-in time as 0.0 while
the writer stores time.monotonic() into the shared memory, and how? usage: hb_zero_probe.py MODE SECONDS
MODE pack:  writer uses struct.pack_into("<d", mm, 0, t)        (the brain's _checkin_loop as shipped)
MODE slice: writer uses mm[0:8] = struct.pack("<d", t)          (one copy, no zeroing first)
The reader reads with struct.unpack_from as hb_helper.py does, and counts reads under 1.0 s."""
import mmap, os, struct, sys, time
mode, secs = sys.argv[1], float(sys.argv[2])
fd = os.memfd_create("probe", 0); os.ftruncate(fd, 256)
mm = mmap.mmap(fd, 256)
struct.pack_into("<d", mm, 0, time.monotonic())
pid = os.fork()
if pid == 0:                                   # reader, like the helper
    end = time.monotonic() + secs; n = z = 0; small = []
    while time.monotonic() < end:
        v = struct.unpack_from("<d", mm, 0)[0]; n += 1
        if v < 1.0:
            z += 1
            if len(small) < 3: small.append(v)
    print(f"mode {mode}: reads {n}, reads under 1.0 s: {z}, first values: {small}", flush=True)
    os._exit(0)
end = time.monotonic() + secs + 0.2; w = 0
while time.monotonic() < end:
    t = time.monotonic()
    if mode == "pack":
        struct.pack_into("<d", mm, 0, t)
    else:
        mm[0:8] = struct.pack("<d", t)
    w += 1
os.waitpid(pid, 0)
print(f"mode {mode}: writes {w}, uptime {time.monotonic():.0f} s")
