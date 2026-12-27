import ctypes, pygame as pg
pg.display.init()
pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_ES)
pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 2)
pg.display.set_mode((0, 0), pg.OPENGL | pg.FULLSCREEN)
gl = ctypes.CDLL("libGLESv2.so.2")
gl.glGetString.restype = ctypes.c_char_p
for name, code in (("Vendor", 0x1F00), ("Renderer", 0x1F01), ("Version", 0x1F02), ("GLSL", 0x8B8C)):
    print("%s: %s" % (name, (gl.glGetString(code) or b"unknown").decode()))
ext = (gl.glGetString(0x1F03) or b"").decode().split()
print("Extensions: %d" % len(ext))
print("\n".join(ext))
pg.quit()
