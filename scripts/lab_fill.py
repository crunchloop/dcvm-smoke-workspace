# Lab-only guest memory filler (DCVM live resize phase 3 retest, lab branch
# lab/resize-p3-fill only; never merged to main). Runs as this branch's one
# DAP service (port 3000). Every 20 s it prints one DCVM_LAB_FILL line to the
# guest console (forwarded by the launcher as DCVM_GUEST_CONSOLE): online
# vCPUs, MemTotal/MemFree/MemAvailable, how much it holds, and its last
# checksum pass. When the guest has exactly 3 online vCPUs and MemTotal >=
# 14 GiB it fills FILL_MIB of anonymous memory with random 64 MiB chunks (once
# per process) and keeps each chunk's SHA-256; every 60 s it re-hashes them.
import hashlib, os, socket, threading, time

FILL_MIB = int(os.environ.get("FILL_MIB", "10240"))
WANT_CPUS = int(os.environ.get("FILL_WANT_CPUS", "3"))
WANT_MEMTOTAL_KIB = int(os.environ.get("FILL_WANT_MEMTOTAL_KIB", str(14 << 20)))
VERIFY_S = int(os.environ.get("FILL_VERIFY_S", "60"))
STATUS_S = int(os.environ.get("FILL_STATUS_S", "20"))
PORT = int(os.environ.get("PORT", "3000"))
CHUNK = 64 << 20
chunks, sums = [], []
state = {"fill": "idle", "pass": 0, "ok": 0, "bad": 0, "verify_ms": 0, "fill_ms": 0}
dev = None


def out(msg):
    global dev
    line = "DCVM_LAB_FILL " + msg + "\n"
    for p in ([dev] if dev else ["/dev/ttyS0", "/dev/kmsg", "/dev/console"]):
        try:
            with open(p, "w") as f:
                f.write(("<2>" + line) if p == "/dev/kmsg" else line)
            dev = p
            break
        except Exception:
            continue
    print(line, end="", flush=True)


def online():
    try:
        text = open("/sys/devices/system/cpu/online").read().strip()
    except Exception:
        return len(os.sched_getaffinity(0))
    n = 0
    for part in text.split(","):
        a, _, b = part.partition("-")
        n += (int(b) - int(a) + 1) if b else 1
    return n


def meminfo():
    m = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":", 1)
        if k in ("MemTotal", "MemFree", "MemAvailable"):
            m[k] = int(v.split()[0])
    return m


def fill():
    state["fill"] = "filling"
    t = time.monotonic()
    for _ in range(FILL_MIB * (1 << 20) // CHUNK):
        b = os.urandom(CHUNK)
        chunks.append(b)
        sums.append(hashlib.sha256(b).digest())
    state["fill_ms"] = int((time.monotonic() - t) * 1000)
    state["fill"] = "filled"
    out("event=filled chunks=%d mib=%d fill_ms=%d digest=%s" % (
        len(chunks), len(chunks) * 64, state["fill_ms"],
        hashlib.sha256(b"".join(sums)).hexdigest()[:16]))


def verify():
    t = time.monotonic()
    bad = sum(1 for b, s in zip(chunks, sums) if hashlib.sha256(b).digest() != s)
    state["pass"] += 1
    state["bad" if bad else "ok"] += 1
    state["verify_ms"] = int((time.monotonic() - t) * 1000)
    out("event=verify pass=%d bad_chunks=%d of=%d verify_ms=%d" % (
        state["pass"], bad, len(chunks), state["verify_ms"]))


def serve():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", PORT))
    s.listen(8)
    while True:
        c, _ = s.accept()
        try:
            c.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok")
        finally:
            c.close()


threading.Thread(target=serve, daemon=True).start()
out("event=start pid=%d" % os.getpid())
last_status = last_verify = 0.0
while True:
    now = time.monotonic()
    m = meminfo()
    if state["fill"] == "idle" and online() == WANT_CPUS and m.get("MemTotal", 0) >= WANT_MEMTOTAL_KIB:
        fill()
    if chunks and now - last_verify >= VERIFY_S:
        verify()
        last_verify = time.monotonic()
    if now - last_status >= STATUS_S:
        out("event=status unix=%d online=%d memtotal_kib=%d memfree_kib=%d memavail_kib=%d fill=%s held_mib=%d passes=%d ok=%d bad=%d dev=%s" % (
            int(time.time()), online(), m.get("MemTotal", 0), m.get("MemFree", 0),
            m.get("MemAvailable", 0), state["fill"], len(chunks) * 64,
            state["pass"], state["ok"], state["bad"], dev))
        last_status = now
    time.sleep(2)
