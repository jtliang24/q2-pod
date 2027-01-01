#!/usr/bin/env python3
"""V2.3's own text code on the shipped font, in Unicorn: font_get_glyph, stb_truetype behind it, and the payload's
script.c where the build hooks it. test/m1plus/patch.py's cases use Glyphs; alone, glyphs.py BUILD [stock-demo] prints
the instructions a lookup takes, of a glyph not in the font's cache and of one that is.

Only memory, files and the C library's calls are stand-ins, the hot ones MIPS code (STUBS), so the whole font runs."""
import io, math, pathlib, statistics, struct, sys, tempfile
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN, UC_HOOK_BLOCK, UC_HOOK_CODE
from unicorn.mips_const import *
sys.path[1:1] = [sys.path[0] + '/..']; sys.path.insert(0, sys.path[0] + '/../../tools')  # tools/ first
from mips import load_elf
from build import run, symbols

ARGS = UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_A3
CODE, STACK, HEAP, FILES = 0x1000000, 0x70000000, 0x30000000, 0x20000000
STOP, NAME, GLYPH = CODE + 0xf00, CODE + 0xe00, CODE + 0xe80
FREE_GOT = 0xa079dc  # free's lazy GOT slot, which the payload's free loads (patch.py FREE_GOT)
# The allocator only moves a pointer (at HEAP): Glyphs.glyph winds it back.
STUBS = '''.set noreorder
.globl tk_alloc, tk_free, memcpy, memset, strcmp
tk_alloc: lui $t0, %d; lw $v0, 0($t0); addiu $a0, $a0, 15; srl $a0, $a0, 3; sll $a0, $a0, 3; addu $t1, $v0, $a0
 jr $ra; sw $t1, 0($t0)
tk_free: jr $ra; nop
memcpy: move $v0, $a0; beqz $a2, 2f; nop
1: lbu $t0, 0($a1); addiu $a1, $a1, 1; sb $t0, 0($a0); addiu $a2, $a2, -1; bnez $a2, 1b; addiu $a0, $a0, 1
2: jr $ra; nop
memset: move $v0, $a0; beqz $a2, 2f; nop
1: sb $a1, 0($a0); addiu $a2, $a2, -1; bnez $a2, 1b; addiu $a0, $a0, 1
2: jr $ra; nop
strcmp:
1: lbu $t0, 0($a0); lbu $t1, 0($a1); bne $t0, $t1, 2f; addiu $a0, $a0, 1; bnez $t0, 1b; addiu $a1, $a1, 1
2: jr $ra; subu $v0, $t0, $t1
''' % (HEAP >> 16)


class Glyphs:
    """demo ('demo' or 'stock-demo') of a build folder with its default.ttf open; files: path -> bytes, the player's."""
    def __init__(self, build, demo='demo', files=None, count=False):
        build = pathlib.Path(build)
        self.u = u = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        u.reg_write(UC_MIPS_REG_CP0_STATUS, u.reg_read(UC_MIPS_REG_CP0_STATUS) | 1 << 26 | 1 << 29)
        load_elf(u, (build/demo).read_bytes())
        for at, size in ((CODE, 0x1000), (STACK, 0x10000), (HEAP, 0x1000000), (FILES, 0x4000000)): u.mem_map(at, size)
        self.files, self.open, self.next, self.executed = files or {}, {}, FILES, 0
        syms = symbols(build/'stock-demo'); self.syms = {n.split('@')[0]: a for n, a in syms.items() if a}
        with tempfile.TemporaryDirectory() as tmp:
            asm = pathlib.Path(tmp)/'stubs.S'; asm.write_text(STUBS)
            run('clang', '--target=mipsel-linux-gnu', '-mips32r2', '-c', asm, '-o', asm.with_suffix('.o'))
            run('llvm-objcopy', '-O', 'binary', '-j', '.text', asm.with_suffix('.o'), asm.with_suffix('.bin'))
            u.mem_write(CODE, asm.with_suffix('.bin').read_bytes()); stubs = symbols(asm.with_suffix('.o'))
        for name in ('tk_alloc', 'tk_free', 'memcpy', 'memset', 'strcmp'):
            self.words(self.syms[name], 0x08000000 | (CODE + stubs[name]) >> 2, 0)
        self.words(FREE_GOT, CODE + stubs['tk_free'])
        python = {**{n: self.c(n, f) for n, f in (('sqrtf', math.sqrt), ('floorf', math.floor), ('ceilf', math.ceil))},
                  **{n: self.host(getattr(self, 'c_' + n)) for n in ('tk_calloc', 'calloc', 'malloc', 'strncpy', 'fopen', 'fseek', 'ftell', 'fread',
                                                                    'fileno', 'fclose', 'mmap', 'memcmp')},
                  **{n: self.host(lambda *a: 0) for n in ('clock_gettime', '__udivdi3', 'munmap', 'unlink', '__assert_fail')}}
        for name, hook in python.items():
            if name in self.syms: u.hook_add(UC_HOOK_CODE, hook, begin=self.syms[name], end=self.syms[name])
        if count: u.hook_add(UC_HOOK_BLOCK, self.block)
        self.words(HEAP, HEAP + 16)
        self.font = self.stb((build/'default.ttf').read_bytes(), 'default')

    def block(self, u, at, size, _): self.executed += size//4
    def words(self, at, *values): self.u.mem_write(at, struct.pack(f'<{len(values)}I', *values))
    def word(self, at): return struct.unpack('<I', self.u.mem_read(at, 4))[0]
    def text(self, at): return bytes(self.u.mem_read(at, 256)).split(b'\0')[0].decode()

    def ret(self, reg, value):
        self.u.reg_write(reg, value & 0xffffffff); self.u.reg_write(UC_MIPS_REG_PC, self.u.reg_read(UC_MIPS_REG_RA))

    def c(self, name, f):
        def hook(u, *_):
            x, = struct.unpack('<f', struct.pack('<I', u.reg_read(UC_MIPS_REG_F12) & 0xffffffff))
            self.ret(UC_MIPS_REG_F0, struct.unpack('<I', struct.pack('<f', f(x)))[0])
        return hook

    def host(self, f):
        return lambda u, *_: self.ret(UC_MIPS_REG_V0, f(*(u.reg_read(r) for r in ARGS)))

    def c_malloc(self, n, *_): return self.c_calloc(n, 1)
    def c_tk_calloc(self, n, size, *_): return self.c_calloc(n, size)
    def c_calloc(self, n, size, *_):
        at = self.word(HEAP); self.words(HEAP, at + (n*size + 15 & ~7)); self.u.mem_write(at, bytes(n*size)); return at
    def c_strncpy(self, to, at, n, *_): self.u.mem_write(to, self.text(at).encode()[:n].ljust(n, b'\0')); return to
    def c_memcmp(self, a, b, n, *_): return int(self.u.mem_read(a, n) != self.u.mem_read(b, n))
    def c_fopen(self, path, *_):
        data = self.files.get(self.text(path))
        if data is None: return 0
        self.open[len(self.open) + 1] = [data, 0]; return len(self.open)
    def c_fseek(self, f, at, whence, *_): self.open[f][1] = len(self.open[f][0]) if whence == 2 else at; return 0
    def c_ftell(self, f, *_): return self.open[f][1]
    def c_fread(self, to, size, n, f):
        data, at = self.open[f]; got = data[at:at + size*n]; self.u.mem_write(to, got); self.open[f][1] += len(got); return len(got)//size
    def c_fileno(self, f, *_): return f
    def c_fclose(self, *_): return 0
    def c_mmap(self, *_): return self.place(self.open[self.word(self.u.reg_read(UC_MIPS_REG_SP) + 16)][0])

    def place(self, data):
        at = self.next; self.u.mem_write(at, data); self.next = at + len(data) + 0xffff & ~0xffff; return at

    def call(self, f, *args):
        for r, v in zip(ARGS, args): self.u.reg_write(r, v)
        for r, v in ((UC_MIPS_REG_SP, STACK + 0xf000), (UC_MIPS_REG_RA, STOP), (UC_MIPS_REG_T9, f)): self.u.reg_write(r, v)
        self.u.emu_start(f, STOP); return self.u.reg_read(UC_MIPS_REG_V0)

    def stb(self, data, name):
        self.u.mem_write(NAME, name.encode() + b'\0'); return self.call(self.syms['font_stb_create'], NAME, self.place(data))

    def glyph(self, char, px=20, direct=False):
        """font_get_glyph's answer for char: (its return, glyph_t's bytes, the bitmap). direct: the font's own get_glyph,
        which is all V2.3's font_get_glyph does."""
        self.u.mem_write(GLYPH, bytes(16))
        r = self.call(self.word(self.font + 0x24) if direct else self.syms['font_get_glyph'], self.font, ord(char), px, GLYPH)
        raw = bytes(self.u.mem_read(GLYPH, 16)); _, _, w, h, _, _, pitch, data = struct.unpack('<hhHHHBBI', raw)
        if self.word(HEAP) > HEAP + 0xe00000: self.words(HEAP, HEAP + 0x800000)  # the cache holds a glyph or two of the older
        return r, raw, bytes(self.u.mem_read(data, (pitch or w)*h)) if data and not r else b''

    def cost(self, text, px=23):
        """The mean instructions a lookup of each of text's characters takes: drawn, then from the font's cache."""
        def once(c): self.executed = 0; self.glyph(c, px); return self.executed
        chars = list(dict.fromkeys(text)); return statistics.mean(map(once, chars)), statistics.mean(map(once, chars))


def pack_ttf(chars):
    """A language pack's font: each of chars a square, each its own size, U+E7FF's with no advance (tamil_font_ready)."""
    def square(side):
        pen = TTGlyphPen(None); pen.moveTo((50, 0))
        for x, y in ((50, side), (50 + side, side), (50 + side, 0)): pen.lineTo((x, y))
        pen.closePath(); return pen.glyph()
    names = ['.notdef', *(f'u{ord(c):04X}' for c in chars)]
    font = FontBuilder(1000, isTTF=True); font.setupGlyphOrder(names)
    font.setupCharacterMap({ord(c): n for c, n in zip(chars, names[1:])})
    font.setupGlyf({n: square(600 - 20*i) for i, n in enumerate(names)})
    font.setupHorizontalMetrics({n: (0 if n == 'uE7FF' else 700, 50) for n in names})
    font.setupHorizontalHeader(ascent=800, descent=-200)
    font.setupOS2(); font.setupPost(); out = io.BytesIO(); font.save(out); return out.getvalue()


COSTS = {'Latin': 'Thequickbrownfxjmpsvlazydg0123', 'accented': 'éèüößñçå', 'Cyrillic': 'Приветмр', 'CJK': '中文音乐播放器設定日本語한국어'}
if __name__ == '__main__':
    g = Glyphs(sys.argv[1], *sys.argv[2:3], count=True)
    for name, text in COSTS.items(): print('%-9s drawn %6.0f, cached %4.0f' % (name, *g.cost(text)))
    print('%-9s drawn %6.0f, cached %4.0f' % ('all', *g.cost(''.join(COSTS.values()), 24)))
