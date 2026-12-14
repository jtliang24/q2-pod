#!/usr/bin/env python3
"""tools/rebase.py for one model's lines at a time: the Q2's or the M1 Plus's (docs/rebasing.md, docs/m1plus-sync.md).

  m1plus_rebase.py --side q2|m1 report|apply|check OLD.zip NEW.zip
  m1plus_rebase.py --side q2|m1 refs ZIP BINARY WHAT...
  m1plus_rebase.py --side m1 sites STOCK.zip [--check]   write tools/m1plus_stock_sites.tsv, as docs/rebasing/sitenotes.py

The M1's files hold both models' addresses: tools/m1plus.py's CALL_SITES['q2'], patch/m1plus_q2.inc and the Q2
branches of test/m1plus/ are the Q2's, and the #if M1PLUS regions of shared C are the M1's. This runs upstream's
rebase.py, unchanged, on one model's lines: every other character is masked from it and put back as it was.
--side q2 is the Q2's lines in the M1's files (upstream carries its own); --side m1 is the M1's lines anywhere,
with its own stock map and sites (tools/m1plus_stock_*.tsv). A ZIP may hold the M1's update.bin, a tar laid out
as the Q2's update.tar. Run it with python3 -I, as rebase.py.
"""
import argparse, hashlib, importlib, io, pathlib, re, sys, tarfile, tempfile, types, zipfile
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rebase

ROOT = rebase.ROOT
UPSTREAM = {name: getattr(rebase, name) for name in ('apply', 'report', 'check_tree', 'pins', 'HOMES', 'SKIPPED')}
# The M1's own files; tools/m1plus.py's CALL_SITES['q2'] and patch/m1plus_q2.inc are the Q2's lines in them.
M1_FILES = re.compile(r'(patch/m1plus_|tools/m1plus|tools/release_m1\.py$|test/m1plus/|test/release_m1\.py$|docs/m1plus)')
Q2_FILES = ('patch/m1plus_q2.inc',)
M1_TABLES = ('tools/m1plus_stock_map.tsv', 'tools/m1plus_stock_sites.tsv')
# Never rewritten: history, this tool, and the unit suites, whose addresses are toys (as upstream skips test_rebase.py).
SKIPPED = ('docs/m1plus-progress.md', 'docs/m1plus-changelog.md', 'docs/m1plus-phase4-5-status.md', 'tools/m1plus_rebase.py',
           'test/unit/test_m1plus.py', 'test/unit/test_m1plus_ipod.py', 'test/unit/test_m1plus_q2remote.py',
           'test/unit/test_release_m1.py', 'test/unit/test_ipod.py', 'test/unit/test_m1plus_rebase.py')
HISTORY = re.compile(r'docs/m1plus-validation-')
# The M1's lines in shared files that no #if marks.
SHARED_M1 = {'tools/q2remote.py': r'^M1_GLOBALS = ', 'docs/building.md': r'\bM1\b'}
# The binary a file is about, before upstream's: the M1's player hooks, and the player's tables in tools/m1plus.py.
HOMES = ((r'tools/m1plus\.py@hciplayer$', 'hciplayer', True), (r'patch/m1plus_peq_player_', 'hciplayer', False),
         (r'tools/m1plus(_ipod)?\.py$|patch/m1plus_ipod\.json', 'demo', True))
NOT_SITES = {'tools/m1plus.py PDR_M1PLUS'}  # numbers in a binary's code range that are no address: sitenotes.py's, for the M1
# What a literal in our Python belongs to, for sitenotes.py: an annotated constant too, and a dict entry on its own line.
OWNER_PY = r"^([A-Za-z_]\w*(?:, \w+)*)\s*(?::[^=]*)?=|^def (\w+)|^\s+'(\w+)': "
HCIPLAYER = re.compile(r'^(PLAYER_\w+\b|def patch_player\b)')  # tools/m1plus.py's top-level blocks of hciplayer addresses

M, Q, P, X = b'mqpx'  # what a character is: the M1's, the Q2's, the M1's in hciplayer's tables, neither (another stock's)
FLAG = r'(?<![\w.])(?:is_)?m1plus(?![\w.(])'  # the suites' model flag
TAG = r"(?<![\w.])(?:(Q2)(?! Pod)|(V1\.\d+)|(M1(?: Plus)?)|(V2\.\d+))(?![\w.])"
# A model named before a run of literals: "(Q2 0x42c068)", "V1.32's 0xb10e54, 0xb11584", "V1.36's saver_unlock (0x53ec68)".
WORD = r"(?!(?:Q2|V\d\.\d+|M1)\b)[A-Za-z_][\w'#/-]*(?:\.\w+)*"
TAGGED = re.compile(TAG + rf"(?:'s)?:?[ \t(,]+(?:{WORD}[ \t(,]+){{0,3}}(@?0[xX][0-9a-fA-F]+(?:\s*(?:,|and|or)\s*@?0[xX][0-9a-fA-F]+)*)")
DIRECTIVE = re.compile(r'[ \t]*#[ \t]*(if|ifdef|ifndef|elif|else|endif)\b(.*)')
PURE_C = re.compile(r'\s*(!?)\s*M1PLUS\b\s*(?:/\*.*|//.*|\\)?$')

def lines_of(text):
    """[(start, end)] of each line, its newline left out."""
    out, at = [], 0
    for line in text.split('\n'):
        out.append((at, at + len(line))); at += len(line) + 1
    return out

def side_of(cond):
    """(the model a Python condition holds for, whether it is the flag alone): M, Q or None."""
    cond = cond.strip()
    if re.fullmatch(FLAG, cond): return M, True
    if re.fullmatch(r'not\s+' + FLAG, cond): return Q, True
    if re.search(r'\bor\b', cond): return None, False
    for part in re.split(r'\band\b', cond):
        if re.fullmatch(FLAG, part.strip()): return M, False
        if re.fullmatch(r'not\s+' + FLAG, part.strip()): return Q, False
    return None, False

def other(side): return Q if side == M else M

def skip_string(text, i, step):
    """Past the quoted string whose quote is at i, scanning by step: the index of its other quote."""
    j = i + step
    while 0 <= j < len(text) and text[j] != text[i] and text[j] != '\n': j += step
    return j

def operand(text, i, step):
    """The end of the operand starting at i, scanning by step (-1 back to its start, +1 on to its end): where a
    bracket it did not open closes, or a comma, assignment, colon or comment at its own depth stops it."""
    depth, opens, closes = 0, '([{' if step > 0 else ')]}', ')]}' if step > 0 else '([{'
    while 0 <= i < len(text):
        c = text[i]
        if c in '\'"': i = skip_string(text, i, step)
        elif c in opens: depth += 1
        elif c in closes:
            if not depth: return i
            depth -= 1
        elif not depth and (c in ',:\n' or (c == '#' and step > 0)
                            or (c == '=' and text[i - 1:i] not in ('=', '!', '<', '>') and text[i + 1:i + 2] != '=')): return i
        i += step
    return i

def python_regions(text):
    """[(start, end, side)]: the blocks under `if is_m1plus:` and the like, and the operands of `X if is_m1plus else Y`."""
    out, rows = [], text.split('\n')
    spans = lines_of(text)
    for n, row in enumerate(rows):
        m = re.match(r'([ \t]*)(if|elif|while)\s+(.*?):(.*)$', row)
        if not m or m[2] == 'while': continue
        side, pure = side_of(m[3])
        if side is None or m[2] == 'elif': continue
        indent = len(m[1])
        def block(k, head):
            """The span of the block whose head is row k, and the row after it."""
            body = head.group(head.lastindex)
            if body.strip() and not body.strip().startswith('#'): return (spans[k][1] - len(body), spans[k][1]), k + 1
            j = k + 1
            while j < len(rows) and (not rows[j].strip() or len(rows[j]) - len(rows[j].lstrip()) > indent): j += 1
            return (spans[k][1], spans[j - 1][1]), j
        (a, b), j = block(n, m)
        out.append((a, b, side))
        while pure and j < len(rows):  # elif and else: the other model's
            e = re.match(r'([ \t]*)(?:elif\s+.*?|else\s*):(.*)$', rows[j])
            if not e or len(e[1]) != indent: break
            (a, b), j = block(j, e)
            out.append((a, b, other(side)))
    for m in re.finditer(rf'\bif\s+((?:not\s+)?{FLAG}(?:\s+and\s+[^\n]*?)?)\s+else\b', text):
        side, pure = side_of(m[1])
        start, end = operand(text, m.start() - 1, -1) + 1, operand(text, m.end(), 1)
        out.append((start, m.start(), side))
        if pure: out.append((m.end(), end, other(side)))
    return out

def c_regions(text):
    """[(start, end, side)]: the #if M1PLUS and #if !M1PLUS regions, their #else and #elif the other model's, and
    their directive lines, with a comment carried on by backslashes, the M1's."""
    out, stack = [], []  # each open #if's model, None for one that names no M1PLUS
    spans = lines_of(text)
    rows = text.split('\n')
    n = 0
    while n < len(rows):
        m = DIRECTIVE.match(rows[n])
        last, named = n, False
        while last < len(rows) - 1 and rows[last].endswith('\\'): last += 1
        if m:
            kind, rest = m[1], m[2]
            if kind == 'if':
                pure = PURE_C.match(rest)
                stack.append((Q if pure[1] else M) if pure else None)
                named = bool(pure)
            elif kind in ('ifdef', 'ifndef'): stack.append(None)
            elif stack and stack[-1] is not None and kind in ('elif', 'else'):
                stack[-1] = other(stack[-1]); named = True
            elif kind == 'endif' and stack:
                named = stack[-1] is not None; stack.pop()
        side = M if m and named else next((s for s in reversed(stack) if s is not None), None)
        if side is not None: out.append((spans[n][0], spans[last][1], side))
        n = last + 1
    return out

def block_regions(text, pattern):
    """[(start, end)] of the top-level blocks whose first line matches pattern."""
    out, spans, start = [], lines_of(text), None
    for (a, b), row in zip(spans, text.split('\n')):
        if row[:1].strip() and not row.startswith(('#', ')', ']', '}')):
            if start is not None: out.append((start, a - 1)); start = None
            if pattern.match(row): start = a
    if start is not None: out.append((start, len(text)))
    return out

def call_sites_q2(text):
    """The span of tools/m1plus.py's CALL_SITES['q2'], or None."""
    m = re.search(r"^CALL_SITES\b.*\n    'q2': \{\n(?:.*\n)*?(?=    '\w+': \{\n)", text, re.M)
    return (text.index("    'q2'", m.start()), m.end()) if m else None

def classify(rel, text, q2_version=None):
    """What each character of rel is, a bytearray of M, Q, P and X. A literal tagged with a Q2 version other than
    q2_version is X, neither model's on this run."""
    if rel in M1_TABLES: return bytearray([M]) * len(text)
    mine = bool(M1_FILES.match(rel))
    codes = bytearray([M if mine and rel not in Q2_FILES else Q]) * len(text)
    regions = []
    if rel.endswith(('.c', '.h', '.inc', '.S')): regions += c_regions(text)
    if rel.endswith('.py'): regions += python_regions(text)
    if rel == 'tools/m1plus.py' and call_sites_q2(text): regions.append((*call_sites_q2(text), Q))
    if rel in SHARED_M1:
        regions += [(a, b, M) for (a, b), row in zip(lines_of(text), text.split('\n')) if re.search(SHARED_M1[rel], row)]
    for a, b, side in regions: codes[a:b] = bytes([side]) * (b - a)
    if rel == 'tools/m1plus.py':
        for a, b in block_regions(text, HCIPLAYER): codes[a:b] = codes[a:b].replace(bytes([M]), bytes([P]))
    for m in TAGGED.finditer(text):
        side = M if m[3] or m[4] else Q if not m[2] or q2_version in (None, m[2]) else X
        if side == M and codes[m.start(5)] in (M, P): continue
        a, b = m.start(), m.end()
        codes[a:b] = bytes([side]) * (b - a)
    return codes

def segments(text, codes, owners):
    """Each line of text cut where its owner changes: [[(index, owner or None, start, end)]], a list a line."""
    keys = list(dict.fromkeys(owners.values()))
    table = bytes(keys.index(owners[c]) + 1 if c in owners else 0 for c in range(256))
    marks, out, k = codes.translate(table), [], 0
    for a, b in lines_of(text):
        row = []
        for m in re.finditer(rb'(.)\1*', marks[a:b], re.S):
            row.append((k, keys[m[1][0] - 1] if m[1][0] else None, a + m.start(), a + m.end())); k += 1
        out.append(row)
    return out

TOKEN = re.compile('\x00‹(\\d+)›\x01')  # ‹n› as report prints a masked line

def views(rel, text, codes, side):
    """({view: text}, segments): the texts rebase.py sees of rel on side, every run of characters not the view's
    masked by a token whose digits no pattern of rebase.py reads. The M1's player tables are a view of their own,
    rel@hciplayer, which HOMES gives hciplayer."""
    owners = {M: rel, P: rel + '@hciplayer'} if side == 'm1' else {Q: rel}
    segs = segments(text, codes, owners)
    names = dict.fromkeys(who for row in segs for _, who, _, _ in row if who)
    return {view: '\n'.join(''.join(text[a:b] if who == view else f'\x00‹{k}›\x01' for k, who, a, b in row) for row in segs)
            for view in names}, segs

def merge(text, segs, now):
    """The text of segs with each view's runs as now, {view: its text}, has them."""
    new = {}
    for view, body in now.items():
        for row, line in zip(segs, body.split('\n')):
            chunks, c = TOKEN.split(line)[::2], 0
            for k, who, _, _ in row:
                if who == view: new[k] = chunks[c]
                else: c += 1
    return '\n'.join(''.join(new.get(k, text[a:b]) for k, _, a, b in row) for row in segs)

def scope(texts, side, q2_version=None):
    """{view: text} of texts, {file: text}, for side, and {file: segments} to merge them back by."""
    out, cuts = {}, {}
    for rel, text in texts.items():
        if rel in SKIPPED or HISTORY.match(rel): continue
        if side == 'q2' and (not M1_FILES.match(rel) or rel in M1_TABLES): continue
        mine, segs = views(rel, text, classify(rel, text, q2_version), side)
        if mine: out.update(mine); cuts[rel] = segs
    return out, cuts

def scoped(fn, writes):
    """fn(old, new) run on the side's views of the tree, in a copy outside the repo; what it writes merged back."""
    def run(old, new):
        texts = rebase.read_tree()
        mine, cuts = scope(texts, SIDE, old.version if SIDE == 'q2' else None)
        saved = rebase.ROOT, rebase.tracked
        with tempfile.TemporaryDirectory(prefix='q2-m1rebase-') as work:
            copy = pathlib.Path(work)
            for view, text in mine.items():
                (copy/view).parent.mkdir(parents=True, exist_ok=True); (copy/view).write_text(text)
            rebase.ROOT, rebase.tracked = copy, lambda: list(mine)
            try: result = fn(old, new)
            finally: rebase.ROOT, rebase.tracked = saved
            if writes:
                for rel, segs in cuts.items():
                    now = {view: (copy/view).read_text() for view in mine if view.split('@')[0] == rel}
                    text = merge(texts[rel], segs, now)
                    if text != texts[rel]: (saved[0]/rel).write_text(text)
        return result
    return run

def m1_pins(text, old, new, hashes):
    """rebase.pins for the M1: each SHA-256 and the ZIP's member path, and the version only where it is a whole
    quoted string (as m1plus.py checks it) or a stock table's first line names it; a free-standing V2.1 is prose,
    fixed by hand."""
    text, notes = UPSTREAM['pins'](text, old, types.SimpleNamespace(version=old.version, member=old.member), hashes)
    if old.version != new.version:
        text = text.replace(old.member, new.member)
        text = re.sub(rf'(?<=([\'"])){re.escape(old.version)}(?=\1)', new.version, text)  # "V2.1's ..." is prose
        head, sep, rest = text.partition('\n')
        if rest.startswith('binary\taddress\t'): text = UPSTREAM['pins'](head, old, new, ({}, {}))[0] + sep + rest
    return text, notes

SIDE = 'q2'

def configure(side, put=setattr):
    """Point rebase.py at side's lines, tables and homes."""
    global SIDE
    SIDE = side
    m1 = side == 'm1'
    put(rebase, 'STOCK_MAP', ROOT/(M1_TABLES[0] if m1 else 'tools/stock_map.tsv'))
    # The Q2's sites are upstream's, on its new stock already: none for its lines in our files.
    put(rebase, 'STOCK_SITES', ROOT/(M1_TABLES[1] if m1 else 'tools/m1plus_no_sites.tsv'))
    put(rebase, 'TABLES', M1_TABLES if m1 else ())
    put(rebase, 'SKIPPED', UPSTREAM['SKIPPED'] + SKIPPED)
    put(rebase, 'HOMES', HOMES + UPSTREAM['HOMES'])
    put(rebase, 'Stock', Stock)
    put(rebase, 'pins', m1_pins if m1 else UPSTREAM['pins'])
    for name, writes in (('apply', True), ('report', False), ('check_tree', False)): put(rebase, name, scoped(UPSTREAM[name], writes))

class Stock(rebase.Stock):
    """A stock ZIP, opened: rebase.Stock's, whose member may also be the M1's update.bin, with its hash."""
    def __init__(self, zip_path, work):  # pragma: no mutate block
        raw = pathlib.Path(zip_path).read_bytes()
        self.sha = hashlib.sha256(raw).hexdigest()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members = [n for n in z.namelist() if n.endswith(('/update.tar', '/update.bin'))]
            rebase.check(len(members) == 1, f'{zip_path}: no single update.tar or update.bin')
            self.member = members[0]
            tar = z.read(self.member)
        self.member_sha = hashlib.sha256(tar).hexdigest()
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            files = ((m.name, t.extractfile(m)) for m in t.getmembers())
            self.blobs = {name: f.read() for name, f in files if f}
        self.version = self.blobs['firmware_v20.info'].decode().splitlines()[1]
        rebase.check(re.fullmatch(r'V[0-9]+(?:\.[0-9]+)+', self.version), f'{zip_path}: version {self.version!r} is no stock version (as V2.1 is)')
        rebase.check(re.fullmatch(r'[A-Za-z0-9 ._-]+/update\.(tar|bin)', self.member), f'{zip_path}: folder {self.member!r} is no update.tar or update.bin in a plainly named folder')
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix=self.sha[:12] + '-', dir=work))
        self.squashfs = self.dir/'rootfs.squashfs'
        self.squashfs.write_bytes(self.blobs['recovery-update/rootfs.squashfs'])
        self.root = None
    def hashes(self):  # pragma: no mutate block
        out = super().hashes()
        out.setdefault(self.member_sha, 'the ' + self.member.rsplit('/', 1)[1])
        return out

def site_table(text):
    """sitenotes.py's table with the player view's name as the file's."""
    return text.replace('@hciplayer', '')

def sites(args, check_only):  # pragma: no mutate block
    """docs/rebasing/sitenotes.py on the M1's lines: tools/m1plus_stock_sites.tsv."""
    rebase.check(SIDE == 'm1' and len(args) == 1, '--side m1 sites STOCK.zip [--check]')
    sys.path.insert(0, str(ROOT/'docs/rebasing'))
    notes: Any = importlib.import_module('sitenotes')
    with tempfile.TemporaryDirectory(prefix='q2-m1sites-') as work:
        stock = Stock(args[0], work)
        mine, _ = scope(rebase.read_tree(), 'm1')
        copy = pathlib.Path(work)/'tree'
        for view, text in mine.items():
            (copy/view).parent.mkdir(parents=True, exist_ok=True); (copy/view).write_text(text)
        rebase.tracked, notes.ROOT, notes.NOT_SITES = (lambda: list(mine)), copy, notes.NOT_SITES | NOT_SITES
        notes.OWNER = {**notes.OWNER, '.py': OWNER_PY}
        text, loose = notes.table(stock, work)
    text = site_table(text)
    for line in loose: print(f'in no named function (name it in {M1_TABLES[0]}, or the literal is another binary\'s): {site_table(line)}', file=sys.stderr)
    table = ROOT/M1_TABLES[1]
    if check_only:
        if not table.exists() or table.read_text() != text: sys.exit(f'{M1_TABLES[1]} is not current: run tools/m1plus_rebase.py --side m1 sites')
    else: table.write_text(text)
    print(f'{text.count(chr(10)) - 2} sites, {len(loose)} in no named function')
    return 0

def main(argv=None):  # pragma: no mutate block
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--side', choices=('q2', 'm1'), required=True)
    ap.add_argument('--check', action='store_true', help='sites: write nothing, and fail if the table is not current')
    a, rest = ap.parse_known_args(argv)
    configure(a.side)
    if rest[:1] == ['sites']:
        try: return sites(rest[1:], a.check)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc: ap.error(str(exc))
    return rebase.main(rest)

if __name__ == '__main__':
    sys.exit(main())
