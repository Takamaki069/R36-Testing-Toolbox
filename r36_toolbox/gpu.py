import ctypes as C, glob, os, sys, time, subprocess
import pygame as pg
HERE = os.path.dirname(os.path.abspath(__file__))
target, minutes, stopkey, dev = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]

def read(p):
    try:
        with open(p) as f: return f.read().strip()
    except OSError: return ""

def set_max(hz):
    p = dev + "/max_freq"
    try:
        with open(p, "w") as f: f.write(str(hz))
    except OSError:
        subprocess.run(["sudo", "-n", "tee", p], input=str(hz).encode(), stdout=subprocess.DEVNULL, timeout=5)
    return read(p) == str(hz)

def temp():
    v = [int(x) for x in map(read, glob.glob("/sys/class/thermal/thermal_zone*/temp")) if x.isdigit()]
    return max(v) / 1000 if v else 0

def volts():
    for d in glob.glob("/sys/class/regulator/*"):
        v = read(d + "/microvolts")
        if read(d + "/name") in ("vdd_logic", "vdd_gpu") and v.isdigit(): return "%.3f V" % (int(v) / 1e6)
    return "unknown"

pg.display.init(); pg.font.init(); pg.joystick.init()
joy = pg.joystick.Joystick(0) if pg.joystick.get_count() else None
pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_ES)
pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 2)
sw, sh = pg.display.set_mode((0, 0), pg.OPENGL | pg.DOUBLEBUF | pg.FULLSCREEN).get_size()
pg.mouse.set_visible(False)
gl = C.CDLL("libGLESv2.so.2")
gl.glVertexAttribPointer.argtypes = [C.c_uint, C.c_int, C.c_uint, C.c_ubyte, C.c_int, C.c_void_p]

VS = b"attribute vec2 p;varying vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}"
SCENE = b"""precision highp float;varying vec2 uv;
void main(){vec2 z=uv*6.0-3.0;vec3 c=vec3(0.0);
for(int i=0;i<64;i++){z=vec2(sin(z.x*1.7+z.y),cos(z.y*1.3-z.x))*1.9;c+=fract(vec3(z,z.x*z.y));}
gl_FragColor=vec4(c/64.0,1.0);}"""
PANEL = b"precision mediump float;varying vec2 uv;uniform sampler2D t;void main(){gl_FragColor=texture2D(t,uv);}"

def program(fs):
    p = gl.glCreateProgram()
    for kind, src in ((0x8B31, VS), (0x8B30, fs)):
        s = gl.glCreateShader(kind)
        gl.glShaderSource(s, 1, C.byref(C.c_char_p(src)), None)
        gl.glCompileShader(s); gl.glAttachShader(p, s)
    gl.glBindAttribLocation(p, 0, b"p"); gl.glLinkProgram(p)
    ok = C.c_int(); gl.glGetProgramiv(p, 0x8B82, C.byref(ok))
    if not ok.value: sys.exit("shader failed")
    return p

scene, panel = program(SCENE), program(PANEL)
quad = (C.c_float * 8)(-1, -1, 1, -1, -1, 1, 1, 1)
gl.glVertexAttribPointer(0, 2, 0x1406, 0, 0, C.cast(quad, C.c_void_p))
gl.glEnableVertexAttribArray(0)
tex = C.c_uint(); gl.glGenTextures(1, C.byref(tex)); gl.glBindTexture(0x0DE1, tex)
for k, v in ((0x2801, 0x2601), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
    gl.glTexParameteri(0x0DE1, k, v)
size = min(512, sh, sw * 11 // 20)
buf = C.create_string_buffer(size * size * 4)
font = pg.font.Font(None, 30)

def render():
    x, y = sw - size, (sh - size) // 2
    gl.glViewport(x, y, size, size); gl.glUseProgram(scene)
    for _ in range(3):
        gl.glDrawArrays(5, 0, 4); gl.glFinish()
    gl.glReadPixels(x, y, size, size, 0x1908, 0x1401, buf)
    return buf.raw

def show(rows):
    s = pg.Surface((360, 360), pg.SRCALPHA); s.fill((16, 18, 24, 255))
    for i, line in enumerate(rows):
        s.blit(font.render(line, True, (235, 235, 235)), (14, 14 + i * 34))
    gl.glTexImage2D(0x0DE1, 0, 0x1908, 360, 360, 0, 0x1908, 0x1401, pg.image.tostring(s, "RGBA", True))
    w = sw - size
    gl.glViewport(0, (sh - w) // 2, w, w); gl.glUseProgram(panel); gl.glDrawArrays(5, 0, 4)

def stop_pressed():
    return any((e.type == pg.JOYBUTTONDOWN and e.button == stopkey) or
               (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE) for e in pg.event.get())

low = min(int(f) for f in read(dev + "/available_frequencies").split())
state, ref = "RUNNING", None
if set_max(low):
    ref = render()
    if render() != ref: state = "FAILED: unstable at lowest clock"
else: state = "FAILED: cannot set clock"
if state == "RUNNING" and not set_max(target): state = "FAILED: clock refused"

log = open(os.path.join(HERE, "gpu_log.txt"), "a")
def note(t):
    log.write(t + "\n"); log.flush(); os.fsync(log.fileno())
note("--- gpu stress %s limit=%d MHz %d min" % (time.ctime(), target // 1000000, minutes))
start, nxt, frames, errors, last, fps, el, peak = time.time(), 0, 0, 0, 0, 0, 0, 0
rows, done = [], False
while not stop_pressed():
    gl.glClear(0x4000)
    if state == "RUNNING":
        if render() != ref: errors += 1
        frames += 1
        el = time.time() - start
    t = temp(); peak = max(peak, t)
    if state == "RUNNING":
        if el >= minutes * 60: state = "FINISHED"
        if t >= 90: state = "STOPPED: TOO HOT"
        if gl.glGetError(): state = "STOPPED: GL ERROR"
    if state != "RUNNING" and not done:
        done = True; nxt = 0
    if time.time() >= nxt:
        fps = (frames - last) / max(time.time() - nxt + 1, 1) if nxt else 0
        last, nxt = frames, time.time() + 1
        cur = read(dev + "/cur_freq"); mhz = "%d MHz" % (int(cur) // 1000000) if cur.isdigit() else "unknown"
        rows = [state[:28], "FPS %.1f" % fps, "Clock " + mhz, "Limit %d MHz" % (target // 1000000),
                "Temp %.0f C (peak %.0f)" % (t, peak), "Elapsed %02d:%02d" % divmod(int(el), 60),
                "Left %02d:%02d" % divmod(max(0, int(minutes * 60 - el)), 60),
                "Errors %d / %d" % (errors, frames), "Volts " + volts(), "B: Stop / Back"]
        note("%ds temp=%.0f clock=%s frames=%d errors=%d %s" % (el, t, mhz, frames, errors, state))
    show(rows)
    pg.display.flip()
    if done: time.sleep(0.05)
note("end errors=%d" % errors)
pg.quit()
