#!/usr/bin/env python3
"""R36 Toolbox v0.1 - diagnostics for ArkOS / dArkOS handhelds."""
import os, glob, math, time, json, hashlib, mmap, random, shutil, platform, threading
import array, subprocess, textwrap
import pygame as pg

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "buttons.json")
W, H = 640, 480
BG, FG, DIM, HI, OK, BAD = (16,18,24), (235,235,235), (130,135,150), (255,190,40), (80,220,120), (255,90,90)

pg.init()
screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
canvas = pg.Surface((W, H))
font, big = pg.font.Font(None, 28), pg.font.Font(None, 40)
pg.mouse.set_visible(False)
joy = pg.joystick.Joystick(0) if pg.joystick.get_count() else None
if joy: joy.init()
clock = pg.time.Clock()
# GO gamepad layout; "Redo button setup" saves an override to buttons.json
keys = {"a": 1, "b": 0, "x": 2, "y": 3, "l1": 4, "r1": 5, "l2": 6, "r2": 7,
        "select": 12, "start": 13, "up": 8, "down": 9, "left": 10, "right": 11,
        "l3": 14, "r3": 15, "fn": 16}
stick_held = None
labels = {}

def read(path, default="unknown"):
    try:
        with open(path, errors="ignore") as f:
            return f.read().replace("\0", "").strip() or default
    except OSError:
        return default

def text(s, x, y, color=FG, f=None):
    canvas.blit((f or font).render(str(s), True, color), (x, y))

def frame(title, hint="B: Back"):
    canvas.fill(BG)
    text(title, 20, 14, HI, big)
    text(hint, 20, H - 30, DIM)

def flip():
    sw, sh = screen.get_size()
    k = min(sw / W, sh / H)
    size = (int(W * k), int(H * k))
    screen.fill(BG)
    screen.blit(pg.transform.scale(canvas, size), ((sw - size[0]) // 2, (sh - size[1]) // 2))
    pg.display.flip()
    clock.tick(30)

def inputs():
    """Named presses from buttons, D-pad hat, either stick or a keyboard."""
    global stick_held
    out = []
    kb = {pg.K_UP:"up", pg.K_DOWN:"down", pg.K_LEFT:"left", pg.K_RIGHT:"right",
          pg.K_RETURN:"a", pg.K_ESCAPE:"b"}
    for e in pg.event.get():
        if e.type == pg.QUIT: raise SystemExit
        if e.type == pg.KEYDOWN and e.key in kb: out.append(kb[e.key])
        if e.type == pg.JOYBUTTONDOWN:
            out += [n for n, i in keys.items() if i == e.button]
        if e.type == pg.JOYHATMOTION:
            x, y = e.value
            if y: out.append("up" if y > 0 else "down")
            if x: out.append("right" if x > 0 else "left")
    if joy:
        now = None
        for i in (1, 3):
            if i < joy.get_numaxes() and abs(joy.get_axis(i)) > 0.7:
                now = "down" if joy.get_axis(i) > 0 else "up"
        if now and now != stick_held: out.append(now)
        stick_held = now
    return out

def learn_keys(redo=False):
    if not redo:
        try:
            keys.update(json.loads(read(CFG, "")))
        except ValueError:
            pass
        labels.update(keys)
        return
    if not joy: return
    labels.clear()
    for name in "a b x y l1 r1 l2 r2 select start up down left right l3 r3 fn".split():
        pg.event.clear()
        end, got = time.time() + 6, False
        while not got and time.time() < end:
            frame("Button setup", "Not on your console or broken? Wait to skip.")
            text("Press %s   (%d)" % (name.upper(), end - time.time()), 20, 200, FG, big)
            flip()
            for e in pg.event.get():
                if e.type == pg.JOYBUTTONDOWN and e.button not in labels.values():
                    keys[name] = labels[name] = e.button
                    got = True
                elif e.type == pg.JOYHATMOTION and e.value != (0, 0):
                    got = True
    if not labels:
        labels.update(keys)
        return
    try:
        with open(CFG, "w") as f: json.dump(labels, f)
    except OSError:
        pass

def menu(title, items):
    sel = 0
    while True:
        for k in inputs():
            if k == "up": sel = (sel - 1) % len(items)
            if k == "down": sel = (sel + 1) % len(items)
            if k == "b": return
            if k == "a" and items[sel][1]: items[sel][1]()
        frame(title, "D-pad/stick: Move   A: Select   B: Back")
        for i, (label, fn) in enumerate(items):
            color = HI if i == sel else FG if fn else DIM
            text(("> " if i == sel else "  ") + label + ("" if fn else "  (coming soon)"),
                 30, 70 + i * 40, color)
        flip()

def temp():
    v = read("/sys/class/thermal/thermal_zone0/temp", "")
    return int(v) / 1000 if v.isdigit() else None

def mhz(path, div):
    v = read(path, "")
    return "%d MHz" % (int(v) // div) if v.isdigit() else "unknown"

def cpu_clock():
    return mhz("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", 1000)

def gpu_clock():
    p = glob.glob("/sys/class/devfreq/*gpu*/cur_freq")
    return mhz(p[0], 1000000) if p else "unknown"

def sysinfo():
    osname = "unknown"
    for line in read("/etc/os-release", "").splitlines():
        if line.startswith("PRETTY_NAME="): osname = line.split("=", 1)[1].strip('"')
    mem = dict(l.split(":", 1) for l in read("/proc/meminfo", "").splitlines())
    bat = glob.glob("/sys/class/power_supply/*/capacity")
    nets = [n for n in os.listdir("/sys/class/net") if n != "lo"]
    rows = [("Model", read("/proc/device-tree/model")), ("OS", osname),
            ("Kernel", platform.release()),
            ("CPU", "%s cores, %s" % (os.cpu_count(), cpu_clock())),
            ("Governor", read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")),
            ("GPU clock", gpu_clock()),
            ("Temp", "%.0f C" % temp() if temp() else "unknown"),
            ("RAM", mem.get("MemTotal", "unknown").strip()),
            ("Battery", read(bat[0]) + " %" if bat else "unknown"),
            ("Screen", "%dx%d" % screen.get_size()),
            ("Network", ", ".join(nets) or "none detected"),
            ("Bluetooth", ", ".join(os.listdir("/sys/class/bluetooth"))
             if os.path.isdir("/sys/class/bluetooth") and os.listdir("/sys/class/bluetooth")
             else "none detected")]
    for path, label in (("/roms", "SD1 /roms"), ("/roms2", "SD2 /roms2")):
        if os.path.isdir(path):
            u = shutil.disk_usage(path)
            rows.append((label, "%.1f of %.1f GB free" % (u.free / 1e9, u.total / 1e9)))
    return rows

def show_info():
    while "b" not in inputs():
        frame("System Info")
        for i, (k, v) in enumerate(sysinfo()):
            text(k, 20, 60 + i * 27, DIM)
            text(v[:45], 170, 60 + i * 27)
        flip()

def save_report():
    path = os.path.join(HERE, time.strftime("report_%Y%m%d_%H%M%S.txt"))
    try:
        with open(path, "w") as f:
            f.writelines("%s: %s\n" % r for r in sysinfo())
        msg = "Saved " + path
    except OSError as e:
        msg = str(e)
    while "b" not in inputs():
        frame("Report"); text(msg, 20, 200); flip()

def button_test():
    seen, last, combo = set(), time.time(), None
    while joy:
        inputs()
        down = [i for i in range(joy.get_numbuttons()) if joy.get_button(i)]
        hats = [joy.get_hat(i) for i in range(joy.get_numhats())]
        seen.update(down)
        if down or any(h != (0, 0) for h in hats): last = time.time()
        if keys["select"] in down and keys["start"] in down:
            combo = combo or time.time()
            if time.time() - combo > 1: return
        else: combo = None
        if time.time() - last > 15: return
        frame("Button Test", "Hold Select+Start to exit, or wait 15 s idle")
        names = {i: n.upper() for n, i in labels.items()}
        for i in range(joy.get_numbuttons()):
            x, y = 20 + (i % 6) * 102, 70 + (i // 6) * 55
            color = HI if i in down else OK if i in seen else DIM
            pg.draw.rect(canvas, color, (x, y, 90, 42), 0 if i in down else 2)
            text(names.get(i, i), x + 12, y + 12, BG if i in down else color)
        text("Hat: %s    Tested: %d/%d" % (hats, len(seen), joy.get_numbuttons()), 20, 400)
        flip()

def stick_test():
    bins = [[0.0] * 36, [0.0] * 36]
    drift, until, samples = None, 0, []
    while joy:
        k = inputs()
        if "b" in k: return
        if "a" in k: until, samples = time.time() + 3, []
        ax = [joy.get_axis(i) if i < joy.get_numaxes() else 0 for i in range(4)]
        if until:
            samples.append((math.hypot(*ax[:2]), math.hypot(*ax[2:])))
            if time.time() > until:
                drift, until = [max(s[n] for s in samples) for n in (0, 1)], 0
        frame("Sticks: drift and circle", "Roll both sticks around edge.  A: drift test  B: Back")
        for n in (0, 1):
            x, y = ax[n * 2], ax[n * 2 + 1]
            cx, r = 170 + n * 300, math.hypot(x, y)
            if r > 0.5 and not until:
                b = int((math.atan2(y, x) + math.pi) / (2 * math.pi) * 36) % 36
                bins[n][b] = max(bins[n][b], r)
            pg.draw.circle(canvas, DIM, (cx, 190), 100, 1)
            for b, v in enumerate(bins[n]):
                a = (b + 0.5) / 36 * 2 * math.pi - math.pi
                pg.draw.circle(canvas, OK if v > 0.9 else BAD,
                    (int(cx + math.cos(a) * 110), int(190 + math.sin(a) * 110)), 4)
            pg.draw.circle(canvas, HI, (int(cx + x * 100), int(190 + y * 100)), 6)
            text("X %+.3f  Y %+.3f" % (x, y), cx - 90, 310)
            text("Edge coverage %d/36" % sum(v > 0.9 for v in bins[n]), cx - 90, 340)
            if drift:
                text("Rest offset %.3f" % drift[n], cx - 90, 370)
                text("Dead zone %d%%+" % math.ceil((drift[n] + 0.03) * 100), cx - 90, 398)
        if until: text("Don't touch the sticks...", 200, 55, HI)
        flip()

def rumble():
    ok = bool(joy and hasattr(joy, "rumble") and joy.rumble(1.0, 1.0, 1000))
    msg = "Rumble sent. Did it vibrate?" if ok else "Rumble not available through SDL"
    while "b" not in inputs():
        frame("Rumble Test"); text(msg, 20, 200); flip()

def screen_test():
    pages = [(255,0,0), (0,255,0), (0,0,255), (255,255,255), (0,0,0), "gradient", "grid"]
    i = 0
    while True:
        for k in inputs():
            if k == "b": return
            if k in ("a", "right", "down"): i = (i + 1) % len(pages)
        p, (w, h) = pages[i], screen.get_size()
        if p == "gradient":
            for x in range(w):
                v = x * 255 // w
                for n, c in enumerate(((v,0,0), (0,v,0), (0,0,v), (v,v,v))):
                    screen.fill(c, (x, n * h // 4, 1, h // 4 + 1))
        elif p == "grid":
            screen.fill((0,0,0))
            for x in range(0, w, 32): screen.fill(FG, (x, 0, 1, h))
            for y in range(0, h, 32): screen.fill(FG, (0, y, w, 1))
        else:
            screen.fill(p)
        pg.display.flip(); clock.tick(30)

def cpu_test(minutes):
    stop, stats = threading.Event(), {"rounds": 0, "errors": 0}
    work = lambda: hashlib.pbkdf2_hmac("sha256", b"r36", b"toolbox", 20000)
    good = work()
    def worker():
        while not stop.is_set():
            if work() != good: stats["errors"] += 1
            stats["rounds"] += 1
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(os.cpu_count() or 4)]
    for t in threads: t.start()
    start, next_log, peak, prev = time.time(), 0, 0, (0, 0)
    state, load, elapsed = "RUNNING", 0, 0
    log = open(os.path.join(HERE, "cpu_log.txt"), "a")
    log.write("--- start %s, %d min ---\n" % (time.ctime(), minutes))
    while True:
        if "b" in inputs(): break
        t = temp() or 0
        peak = max(peak, t)
        if state == "RUNNING":
            elapsed = time.time() - start
            if elapsed >= minutes * 60: state = "FINISHED"
            if t >= 90: state = "STOPPED: TOO HOT"
            if state != "RUNNING": stop.set()
        if time.time() >= next_log:
            v = [int(x) for x in read("/proc/stat", "cpu 0 0 0 0 0").split("\n")[0].split()[1:9]]
            total, idle = sum(v), sum(v[3:5])
            if total > prev[0]: load = 100 * (1 - (idle - prev[1]) / (total - prev[0]))
            prev, next_log = (total, idle), time.time() + 1
            if state == "RUNNING":
                log.write("%ds temp=%.0f clock=%s errors=%d\n" % (elapsed, t, cpu_clock(), stats["errors"]))
                log.flush(); os.fsync(log.fileno())
        frame("CPU Stress Test", "B: Stop / Back")
        rows = [("Status", state), ("Elapsed", "%02d:%02d" % divmod(int(elapsed), 60)),
                ("Remaining", "%02d:%02d" % divmod(max(0, int(minutes * 60 - elapsed)), 60)),
                ("Temp", "%.0f C (peak %.0f)" % (t, peak) if t else "unknown"),
                ("Clock", cpu_clock()), ("Load", "%d%%" % load),
                ("Checks", stats["rounds"]), ("Errors", stats["errors"])]
        for i, (k, v) in enumerate(rows):
            text(k, 40, 75 + i * 40, DIM)
            text(v, 220, 75 + i * 40, BAD if k == "Errors" and stats["errors"] else FG)
        flip()
    stop.set()
    for t in threads: t.join()
    log.write("end errors=%d\n" % stats["errors"]); log.close()

def drop_cache(fd):
    os.fsync(fd)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)

def sd_worker(root, s, stop):
    path = os.path.join(root, ".toolbox_%d.tmp" % os.getpid())
    chunk, count, fd = 4 << 20, 256, None
    base = os.urandom(chunk)
    data = lambda i: i.to_bytes(8, "little") + base[8:]
    try:
        if shutil.disk_usage(root).free < 1200 << 20:
            s["status"] = "Need 1.2 GB free"; return
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        for phase in ("Write", "Read"):
            s["status"] = phase + "ing"
            drop_cache(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            spent = 0
            for i in range(count):
                if stop.is_set(): return
                expect = data(i)
                t = time.time()
                if phase == "Write":
                    view = memoryview(expect)
                    while view: view = view[os.write(fd, view):]
                    os.fdatasync(fd)
                else:
                    got = os.read(fd, chunk)
                spent += time.time() - t
                if phase == "Read" and got != expect: s["errors"] += 1
                s[phase] = "%.1f MB/s" % ((i + 1) * chunk / 1e6 / max(spent, 1e-6))
                s["progress"] = "%d / 1024 MB" % ((i + 1) * 4)
        # random 4K, uncached reads then synced writes
        for phase, n in (("Random 4K read", 500), ("Random 4K write", 200)):
            s["status"] = phase
            drop_cache(fd)
            os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_RANDOM)
            t = time.time()
            for i in range(n):
                if stop.is_set(): return
                off = random.randrange(count * chunk // 4096) * 4096
                if phase.endswith("read"): os.pread(fd, 4096, off)
                else:
                    os.pwrite(fd, base[:4096], off); os.fdatasync(fd)
                s["progress"] = "%d / %d" % (i + 1, n)
                s[phase] = "%.2f MB/s" % ((i + 1) * 4096 / 1e6 / max(time.time() - t, 1e-6))
        s["status"] = "FINISHED"
    except OSError as e:
        s["status"] = "Failed: %s" % e.strerror
    finally:
        if fd is not None:
            os.close(fd); os.remove(path)

def sd_test(root):
    if root == "/roms2" and not os.path.ismount(root):
        s, stop, t = {"status": "No SD2 mounted at /roms2", "errors": 0}, threading.Event(), None
    else:
        s, stop = {"status": "Starting", "errors": 0}, threading.Event()
        t = threading.Thread(target=sd_worker, args=(root, s, stop))
        t.start()
    start, end = time.time(), None
    try:
        while "b" not in inputs():
            if not (t and t.is_alive()): end = end or time.time()
            frame("SD Speed: " + root, "B: Stop / Back")
            names = ("status", "progress", "Write", "Read", "Random 4K read", "Random 4K write", "errors")
            for i, k in enumerate(names):
                text(k.capitalize() if k.islower() else k, 30, 75 + i * 42, DIM)
                text(s.get(k, "-"), 250, 75 + i * 42)
            text("Time %d s" % ((end or time.time()) - start), 30, 390, HI)
            flip()
    finally:
        stop.set()
        if t: t.join()

def ram_test(minutes=5):
    size = 16 << 20
    s = {"status": "Allocating", "mb": 0, "passes": 0, "errors": 0}
    stop = threading.Event()
    def worker():
        blocks = []
        try:
            avail = [int(l.split()[1]) for l in read("/proc/meminfo", "").splitlines()
                     if l.startswith("MemAvailable")]
            n = max(1, ((avail[0] if avail else 200000) - 150000) // (size >> 10))
            while len(blocks) < n and not stop.is_set():
                blocks.append(bytearray(size))
                s["mb"] = len(blocks) * 16
            end = time.time() + minutes * 60
            with open(os.path.join(HERE, "ram_log.txt"), "a") as log:
                while time.time() < end and not stop.is_set():
                    for pat in (b"\x00", b"\xff", b"\x55", b"\xaa", os.urandom(4096)):
                        full = pat * (size // len(pat))
                        for phase in ("Writing", "Checking"):
                            s["status"] = phase
                            for b in blocks:
                                if stop.is_set(): return
                                if phase == "Writing": b[:] = full
                                elif b != full: s["errors"] += 1
                        log.write("%s mb=%d errors=%d\n" % (time.ctime(), s["mb"], s["errors"]))
                        log.flush(); os.fsync(log.fileno())
                    s["passes"] += 1
            s["status"] = "FINISHED"
        except (MemoryError, OSError) as e:
            s["status"] = "Failed: %s" % type(e).__name__
        finally:
            blocks.clear()
    t = threading.Thread(target=worker)
    t.start()
    start, end = time.time(), None
    try:
        while "b" not in inputs():
            if not t.is_alive(): end = end or time.time()
            frame("RAM Test (%d min)" % minutes, "B: Stop / Back")
            rows = [("Status", s["status"]), ("Testing", "%d MB" % s["mb"]),
                    ("Full passes", s["passes"]), ("Errors", s["errors"]),
                    ("Elapsed", "%02d:%02d" % divmod(int((end or time.time()) - start), 60)),
                    ("Temp", "%.0f C" % temp() if temp() else "unknown")]
            for i, (k, v) in enumerate(rows):
                text(k, 40, 80 + i * 45, DIM); text(v, 220, 80 + i * 45)
            flip()
    finally:
        stop.set(); t.join()

def audio_test():
    if not pg.mixer.get_init():
        try: pg.mixer.init()
        except pg.error: pass
    init = pg.mixer.get_init()
    sounds = []
    if init and init[1] == -16:
        rate, _, ch = init
        for gains in ((1, 0), (0, 1), (1, 1)):
            a = array.array("h")
            for i in range(rate):
                v = int(9000 * math.sin(2 * math.pi * 440 * i / rate))
                a.extend([v * gains[c % 2] for c in range(ch)])
            sounds.append(pg.mixer.Sound(buffer=a.tobytes()))
    msg = "Choose a channel" if sounds else "No usable audio device"
    while True:
        for k in inputs():
            if k == "b": pg.mixer.stop(); return
            pick = {"left": 0, "right": 1, "a": 2}.get(k)
            if sounds and pick is not None:
                pg.mixer.stop(); sounds[pick].play()
                msg = "Playing: " + ("LEFT", "RIGHT", "BOTH")[pick]
        frame("Speakers / Headphones", "Left / Right / A: Both   B: Back")
        text(msg, 20, 200, FG, big)
        text("Repeat with headphones plugged in", 20, 260, DIM)
        flip()

def power_monitor():
    fields = (("status", 0), ("capacity", 1), ("health", 0), ("online", 0),
              ("voltage_now", 1e6), ("current_now", 1e6))
    while "b" not in inputs():
        frame("Power Monitor")
        y = 60
        for d in sorted(glob.glob("/sys/class/power_supply/*")):
            text(os.path.basename(d), 20, y, HI); y += 28
            for name, div in fields:
                v = read(os.path.join(d, name), "")
                if not v or y > 420: continue
                if div == 1e6 and v.lstrip("-").isdigit():
                    v = "%.3f %s" % (int(v) / div, "V" if name[0] == "v" else "A")
                elif name == "capacity": v += " %"
                text(name.replace("_", " ").capitalize(), 40, y, DIM); text(v, 260, y); y += 26
        flip()

def run(cmd, secs=15):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=secs, universal_newlines=True)
        return r.stdout.strip().splitlines()
    except FileNotFoundError:
        return [cmd[0] + " is not installed"]
    except subprocess.TimeoutExpired:
        return [cmd[0] + " timed out"]

def show_job(title, job):
    out = []
    t = threading.Thread(target=lambda: out.extend(job()), daemon=True)
    t.start()
    top = 0
    while True:
        for k in inputs():
            if k == "b": return
            if k == "down": top = min(top + 1, max(0, len(out) - 13))
            if k == "up": top = max(0, top - 1)
        frame(title, "Up/Down: Scroll   B: Back")
        if t.is_alive(): text("Testing, please wait...", 20, 60, HI)
        for i, line in enumerate(out[top:top + 13]):
            text(line[:58], 20, 60 + i * 27)
        flip()

def wifi_job():
    found = [n for n in os.listdir("/sys/class/net") if n.startswith("wl")]
    if not found: return ["No Wi-Fi adapter detected.", "Plug in a dongle and retry."]
    ping = run(["ping", "-c", "3", "-W", "2", "1.1.1.1"])
    return (["Adapter: " + ", ".join(found), "-- Internet ping --"] + ping[-2:]
            + ["-- Networks (name:signal) --"]
            + run(["nmcli", "-t", "-f", "SSID,SIGNAL", "dev", "wifi", "list", "--rescan", "yes"], 25))

def bt_job():
    path = "/sys/class/bluetooth"
    if not (os.path.isdir(path) and os.listdir(path)):
        return ["No Bluetooth adapter detected."]
    scan = run(["bluetoothctl", "--timeout", "10", "scan", "on"], 20)
    return ["Adapter: " + ", ".join(os.listdir(path)), "-- Devices seen --"] + (
        run(["bluetoothctl", "devices"]) or ["none"]) + ["-- Scan output --"] + scan[:5]

POL = "/sys/devices/system/cpu/cpufreq/policy0/"

def set_max(khz):
    path = POL + "scaling_max_freq"
    try:
        with open(path, "w") as f: f.write(str(khz))
    except OSError:
        subprocess.run(["sudo", "-n", "tee", path], input=str(khz).encode(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    return read(path, "") == str(khz)

def cpu_volts():
    for d in glob.glob("/sys/class/regulator/*"):
        if read(d + "/name") in ("vdd_arm", "vdd_cpu"):
            v = read(d + "/microvolts", "")
            if v.isdigit(): return "%.3f V" % (int(v) / 1e6)
    return "unknown"

def message(msg):
    while "b" not in inputs():
        frame("CPU Max Stress"); text(msg, 20, 200); flip()

def burn_test(khz, minutes):
    old = read(POL + "scaling_max_freq", "")
    low = read(POL + "cpuinfo_min_freq", "")
    if not (old.isdigit() and low.isdigit()): return message("CPU clock control not found")
    exe, proc = "/tmp/r36_burn", None
    st = {"rounds": 0, "errors": 0}
    try:
        shutil.copy(os.path.join(HERE, "burn"), exe); os.chmod(exe, 0o755)
        if not set_max(int(low)): return message("Cannot set clock (needs root or sudo)")
        ref = subprocess.check_output([exe], timeout=120).decode().strip()
        if not set_max(khz): return message("The system refused that clock")
        with open(os.path.join(HERE, "cpu_log.txt"), "a") as log:
            def note(line):
                log.write(line + "\n"); log.flush(); os.fsync(log.fileno())
            note("--- max stress %s limit=%d MHz %d min" % (time.ctime(), khz // 1000, minutes))
            proc = subprocess.Popen([exe, ref], stdout=subprocess.PIPE)
            def reader():
                for line in proc.stdout:
                    st["rounds"], st["errors"] = map(int, line.split())
            threading.Thread(target=reader, daemon=True).start()
            start, tick, peak, state, el = time.time(), 0, 0, "RUNNING", 0
            while "b" not in inputs():
                t = temp() or 0
                peak = max(peak, t)
                if state == "RUNNING":
                    el = time.time() - start
                    if proc.poll() is not None: state = "STOPPED: TEST CRASHED"
                    if el >= minutes * 60: state = "FINISHED"
                    if t >= 90: state = "STOPPED: TOO HOT"
                    if state != "RUNNING":
                        proc.kill(); set_max(int(old)); note(state)
                if state == "RUNNING" and time.time() >= tick:
                    tick = time.time() + 1
                    note("%ds temp=%.0f clock=%s volts=%s checks=%d errors=%d" %
                         (el, t, cpu_clock(), cpu_volts(), st["rounds"], st["errors"]))
                frame("CPU Max Stress", "B: Stop / Back")
                rows = [("Status", state), ("Limit", "%d MHz" % (khz // 1000)),
                        ("Clock now", cpu_clock()), ("Voltage", cpu_volts()),
                        ("Temp", "%.0f C (peak %.0f)" % (t, peak)),
                        ("Elapsed", "%02d:%02d" % divmod(int(el), 60)),
                        ("Remaining", "%02d:%02d" % divmod(max(0, int(minutes * 60 - el)), 60)),
                        ("Checks", st["rounds"]), ("Errors", st["errors"])]
                for i, (k, v) in enumerate(rows):
                    text(k, 40, 65 + i * 40, DIM)
                    text(v, 220, 65 + i * 40, BAD if k == "Errors" and st["errors"] else FG)
                flip()
            note("end errors=%d" % st["errors"])
    except (OSError, subprocess.SubprocessError) as e:
        message("Failed: %s" % e)
    finally:
        if proc: proc.kill()
        set_max(int(old))

def clock_menu():
    freqs = sorted({int(f) for n in ("scaling_available_frequencies", "scaling_boost_frequencies")
                    for f in read(POL + n, "").split() if f.isdigit()}, reverse=True)
    if not freqs: return message("No clock list found")
    def pick(f):
        return lambda: menu("%d MHz limit" % (f // 1000), [
            ("%d min" % m, lambda m=m: burn_test(f, m)) for m in (1, 10, 30)])
    menu("Max clock", [("%d MHz" % (f // 1000), pick(f)) for f in freqs[:10]])

def gl_info():
    global screen
    pg.display.quit()
    try:
        out = run(["python3", os.path.join(HERE, "glinfo.py")], 20)
    finally:
        pg.display.init()
        screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
        pg.mouse.set_visible(False)
    show_job("OpenGL ES", lambda: [l for l in out if not l.startswith(("arm_release", "Failed", "pygame ", "Hello"))])

def results():
    files = [f for pat in ("report_*.txt", "cpu_log.txt", "ram_log.txt")
             for f in glob.glob(os.path.join(HERE, pat))]
    return sorted(files, key=os.path.getmtime, reverse=True)

def view_file(path):
    name = os.path.basename(path)
    lines = [part for l in read(path, "(empty)").splitlines()
             for part in textwrap.wrap(l, 56)]
    last = max(0, len(lines) - 13)
    top = last if name.endswith("log.txt") else 0
    while True:
        for k in inputs():
            if k == "b": return
            step = {"up": -1, "down": 1, "left": -13, "right": 13}.get(k, 0)
            top = max(0, min(last, top + step))
        frame(name, "Up/Down: Line   Left/Right: Page   B: Back")
        for i, line in enumerate(lines[top:top + 13]):
            text(line, 20, 60 + i * 27)
        flip()

def view_results():
    files = results()
    if not files:
        return notice("Results", "No saved results yet.")
    menu("Newest results", [(os.path.basename(f), lambda f=f: view_file(f)) for f in files[:9]])

def cleanup():
    files = results()
    if not files:
        return notice("Cleanup", "Nothing to delete.")
    while True:
        for k in inputs():
            if k == "b": return
            if k == "x":
                failed = 0
                for f in files:
                    try: os.remove(f)
                    except OSError: failed += 1
                return notice("Cleanup", "Deleted %d, failed %d" % (len(files) - failed, failed))
        frame("Cleanup", "X: Delete all   B: Cancel")
        text("Delete %d result files?" % len(files), 20, 180, FG, big)
        text("Reports and CPU/RAM logs. Button map is kept.", 20, 240, DIM)
        flip()

def notice(title, msg):
    while "b" not in inputs():
        frame(title); text(msg, 20, 200); flip()

def main():
    learn_keys()
    menu("R36 Testing Toolbox v0.5", [
        ("System Info", show_info),
        ("Controller", lambda: menu("Controller", [("Button test", button_test),
            ("Sticks: drift / dead zone / circle", stick_test), ("Rumble", rumble), ("Redo button setup", lambda: learn_keys(True))])),
        ("Sound & Vision", lambda: menu("Sound & Vision", [("Dead pixels / colours", screen_test),
            ("Speakers / headphones", audio_test), ("Refresh rate", None)])),
        ("Performance & Stability", lambda: menu("Performance", [
            ("CPU stress 1 min", lambda: cpu_test(1)), ("CPU stress 10 min", lambda: cpu_test(10)),
            ("CPU stress 30 min", lambda: cpu_test(30)), ("RAM test 5 min", ram_test),
            ("CPU max stress (pick clock)", clock_menu),
            ("OpenGL ES info", gl_info),
            ("Vulkan info", lambda: show_job("Vulkan", lambda: run(["vulkaninfo", "--summary"]))),
            ("GPU stress", None)])),
        ("Storage", lambda: menu("Storage", [("Test SD1 (/roms)", lambda: sd_test("/roms")),
            ("Test SD2 (/roms2)", lambda: sd_test("/roms2"))])),
        ("Wireless", lambda: menu("Wireless", [("Wi-Fi test", lambda: show_job("Wi-Fi", wifi_job)),
            ("Bluetooth test", lambda: show_job("Bluetooth", bt_job))])),
        ("Power monitor", power_monitor),
        ("Reports", lambda: menu("Reports", [("Save system report", save_report),
            ("View results", view_results), ("Clean up results", cleanup)])),
    ])

if __name__ == "__main__":
    try:
        main()
    finally:
        pg.quit()
