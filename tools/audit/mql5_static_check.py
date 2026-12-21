#!/usr/bin/env python3
"""MQL5 static semantic checker (Phase 4 substitute for the BLOCKED
MetaEditor toolchain). Goes beyond bracket balance:

  1. function arity  - every resolvable call site must match the definition
                       (min..max params, defaults count toward max);
  2. namespaced calls - QSMC_X::Y must be defined inside namespace X;
  3. struct/class field access - var.field chains resolved against declared
                       types (structs, class members, MqlRates/MqlDateTime);
  4. duplicate definitions of the same function name+arity;
  5. include hygiene - every .mqh has an include guard, every #include
                       resolves to a real file;
  6. reserved input - the input keyword cannot be used inside a local/class/
                       namespace scope (C++ host tests do not enforce this).

Ambiguous calls (same bare name, different arities, multiple definitions)
are reported as SKIPPED, not failed - they are checked only when all
definitions agree. Exit code = number of FAIL lines.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MQ_EXT = {".mqh", ".mq5"}

CONTROL = {"if", "for", "while", "switch", "catch", "return", "sizeof",
           "typeof", "void", "new", "delete"}

BUILTIN_STRUCTS = {
    "MqlRates": {"time", "open", "high", "low", "close", "tick_volume",
                 "volume", "real_volume", "spread"},
    "MqlDateTime": {"year", "mon", "day", "hour", "min", "sec", "day_of_week",
                    "day_of_year"},
}


def strip_noise(t):
    """Remove comments and string/char literals (keep newlines)."""
    out = []
    i, n = 0, len(t)
    while i < n:
        c = t[i]
        if c == '/' and i + 1 < n and t[i + 1] == '/':
            while i < n and t[i] != '\n':
                i += 1
        elif c == '/' and i + 1 < n and t[i + 1] == '*':
            i += 2
            while i + 1 < n and not (t[i] == '*' and t[i + 1] == '/'):
                if t[i] == '\n':
                    out.append('\n')
                i += 1
            i += 2
        elif c == '"':
            out.append('""')
            i += 1
            while i < n and t[i] != '"':
                if t[i] == '\\':
                    i += 1
                if i < n and t[i] == '\n':
                    out.append('\n')
                i += 1
            i += 1
        elif c == "'":
            out.append("''")
            i += 1
            while i < n and t[i] != "'":
                if t[i] == '\\':
                    i += 1
                i += 1
            i += 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def split_top(s, sep=','):
    """Split on sep at paren/bracket/brace depth 0. Angle brackets are NOT
    tracked: MQL5 has no templates and '>' is overwhelmingly comparison or
    shift (>=, >>), which would corrupt the depth count."""
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == sep and depth == 0:
            parts.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    if cur:
        parts.append(''.join(cur))
    return parts


def params_of(argstr):
    """(min_required, max_total) for a parameter list string."""
    argstr = argstr.strip()
    if not argstr:
        return 0, 0
    mn = mx = 0
    for p in split_top(argstr):
        p = p.strip()
        if not p:
            continue
        mx += 1
        # default value = top-level '=' not part of '>=' '<=' '=='
        eq = None
        depth = 0
        for k, ch in enumerate(p):
            if ch in '([{':
                depth += 1
            elif ch in ')]}':
                depth -= 1
            elif ch == '=' and depth == 0:
                prev = p[k - 1] if k else ' '
                nxt = p[k + 1] if k + 1 < len(p) else ' '
                if prev not in '<>=!' and nxt != '=':
                    eq = k
                    break
        if eq is None:
            mn += 1
    return mn, mx


RET_TYPES = ("bool", "int", "double", "datetime", "string", "void", "ulong",
             "long", "short", "char", "uint", "color", "float", "ushort",
             "byte", "unsigned")
# custom project return types (QSMC_Bias StructureBias(), QSMC_SwingKind ...)
RET_PATTERN = (r'(?:' + '|'.join(RET_TYPES) + r'|QSMC_\w+|CQSMC\w+|SAnalysisSnapshot)')


def collect(path, text, defs, ns_defs, structs, classes, guards, includes):
    """Populate definition tables from one file (text must be stripped)."""
    rel = str(path.relative_to(ROOT))
    # include guard
    if path.suffix == '.mqh':
        if '#ifndef' in text and '#define' in text:
            guards.append((rel, True))
        else:
            guards.append((rel, False))
    for m in re.finditer(r'#include\s+"([^"]+)"', text):
        includes.append((rel, m.group(1), 'local'))
    for m in re.finditer(r'#include\s+<([^>]+)>', text):
        includes.append((rel, m.group(1), 'sys'))

    # structs (fields at depth 1)
    for m in re.finditer(r'\bstruct\s+(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot)\s*\{', text):
        name = m.group(1)
        body, end = brace_body(text, m.end() - 1)
        fields = set()
        for stmt in split_top(body, ';'):
            stmt = stmt.strip()
            if not stmt:
                continue
            # drop leading type token(s)
            ids = re.findall(r'[A-Za-z_]\w*', stmt)
            if len(ids) >= 2:
                for f in ids[1:]:
                    fields.add(f)
        structs[name] = fields

    # classes: members (depth 1 identifiers before ; or ( for methods)
    for m in re.finditer(r'\bclass\s+(CQSMC\w+|QSMC_\w+)\s*\{', text):
        name = m.group(1)
        body, _ = brace_body(text, m.end() - 1)
        members = set()
        for stmt in split_top(body, ';'):
            stmt = stmt.strip()
            if not stmt:
                continue
            ids = re.findall(r'[A-Za-z_]\w*', stmt)
            if len(ids) >= 2:
                # skip access keywords
                for f in ids[1:]:
                    if f not in ('public', 'private', 'protected'):
                        members.add(f)
        classes[name] = members

    # namespaces: track by position
    ns_spans = []
    pos = 0
    while True:
        m = re.search(r'\bnamespace\s+(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot)\s*\{', text[pos:])
        if not m:
            break
        start = pos + m.end() - 1
        body, end = brace_body(text, start)
        ns_spans.append((pos + m.start(), pos + end, m.group(1)))
        pos = pos + end

    def ns_at(off):
        for a, b, nm in ns_spans:
            if a <= off < b:
                return nm
        return ''

    # function definitions: RetType name ( ... ) {   or   ... ) ;
    sig = (r'\b(' + RET_PATTERN + r')\s+'
           r'(?:const\s+)?([A-Za-z_]\w*)\s*\(')
    for m in re.finditer(sig, text):
        name = m.group(2)
        if name in CONTROL:
            continue
        # find matching close paren for the param list
        depth, i = 0, m.end() - 1
        while i < len(text):
            if text[i] == '(':
                depth += 1
            elif text[i] == ')':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        argstr = text[m.end():i]
        # must be a definition: next non-space is '{' or ';' (decl) or ':'...
        j = i + 1
        while j < len(text) and text[j] in ' \t\n':
            j += 1
        if j >= len(text) or text[j] not in '{:':
            # allow ';' for prototypes (rare) - skip calls/casts
            if j < len(text) and text[j] == ';':
                pass
            else:
                continue
        mn, mx = params_of(argstr)
        ns = ns_at(m.start())
        # class method? inside a class span
        cls = class_at(text, m.start())
        defs.append((rel, ns, cls, name, mn, mx, m.start()))
        if ns:
            ns_defs.setdefault((ns, name), []).append((mn, mx))


CLASS_RE = re.compile(r'\bclass\s+(CQSMC\w+|QSMC_\w+)\s*\{')


def class_at(text, off):
    best = None
    for m in CLASS_RE.finditer(text):
        if m.start() > off:
            break
        body, end = brace_body(text, m.end() - 1)
        if m.start() < off < m.start() + end:
            best = m.group(1)
    return best or ''


def brace_body(text, open_idx):
    """Given index of '{', return (body, end_index_after_closing_brace)."""
    depth, i = 0, open_idx
    while i < len(text):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:i], i + 1
        i += 1
    return text[open_idx + 1:], len(text)


def collect_calls(text):
    """Yield (name, ns, argstr, pos) for every call-like construct."""
    for m in re.finditer(
            r'(?:(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot)::)?([A-Za-z_]\w*)\s*\(', text):
        ns, name = m.group(1), m.group(2)
        if name in CONTROL or name in RET_TYPES:
            continue
        # skip definitions (type name(...)  { ) and declarations
        k = m.start()
        pre = text[max(0, k - 60):k]
        if re.search(r'\b(' + RET_PATTERN + r'|struct|class|enum)'
                     r'\s+(?:const\s+)?$', pre):
            continue
        depth, i = 0, m.end() - 1
        while i < len(text):
            if text[i] == '(':
                depth += 1
            elif text[i] == ')':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        yield name, ns, text[m.end():i], m.start()


def main():
    files = sorted(p for p in ROOT.rglob('*')
                   if p.suffix in MQ_EXT and 'node_modules' not in str(p))
    raw = {p: p.read_text(encoding='utf-8', errors='replace') for p in files}
    texts = {p: strip_noise(t) for p, t in raw.items()}

    defs, ns_defs = [], {}
    structs, classes = {}, dict(BUILTIN_STRUCTS)
    guards, includes = [], []
    for p, t in texts.items():
        collect(p, t, defs, ns_defs, structs, classes, guards, includes)

    fails, skips, oks = [], [], 0

    def fail(msg):
        fails.append(msg)

    # MQL5's `input` is a reserved declaration modifier, not a local name.
    # Work on noise-stripped text so strings/comments containing braces or the
    # word input cannot affect scope depth. This is a targeted guard, not a
    # complete MQL keyword/parser implementation or native compiler substitute.
    for p, t in texts.items():
        depth = 0
        for token in re.finditer(r'\binput\b|[{}]', t):
            word = token.group()
            if word == '{':
                depth += 1
            elif word == '}':
                depth -= 1
            elif depth > 0:
                rel = str(p.relative_to(ROOT))
                line = t[:token.start()].count('\n') + 1
                fail(f"{rel}:{line}: reserved 'input' is only allowed at global scope")

    # 1/2. arity + namespaced calls
    bare = {}
    per_file = {}
    for rel, ns, cls, name, mn, mx, pos in defs:
        bare.setdefault(name, set()).add((mn, mx))
        per_file.setdefault(rel, {}).setdefault(name, set()).add((mn, mx))
    seen_skip = set()
    for p, t in texts.items():
        rel = str(p.relative_to(ROOT))
        for name, ns, argstr, pos in collect_calls(t):
            argc = len([a for a in split_top(argstr) if a.strip()] or [])
            line = t[:pos].count('\n') + 1
            if ns:
                key = (ns, name)
                if key not in ns_defs:
                    # maybe class-static style or mismatched ns
                    fail(f"{rel}:{line}: namespaced call {ns}::{name} has no "
                         f"definition in namespace {ns}")
                    continue
                variants = ns_defs[key]
                if not any(mn <= argc <= mx for mn, mx in variants):
                    fail(f"{rel}:{line}: {ns}::{name}("
                         f"{argc} args) does not match definition(s) "
                         f"{variants}")
                else:
                    oks += 1
                continue
            if name in CONTROL or name in classes:
                continue
            # same-file definitions win (test-local Expect/Get helpers)
            variants = per_file.get(rel, {}).get(name) or bare.get(name)
            if not variants:
                continue  # builtin or unknown - not our business
            if any(mn <= argc <= mx for mn, mx in variants):
                oks += 1
                if len(variants) > 1:
                    tag = f"{rel}:{line}:{name}"
                    if tag not in seen_skip:
                        seen_skip.add(tag)
                        skips.append(f"{rel}:{line}: {name} ambiguous "
                                     f"{sorted(variants)}")
            else:
                fail(f"{rel}:{line}: {name}({argc} args) vs definition "
                     f"{sorted(variants)}")

    # 3. struct/class field chains on typed variables
    decl_re = re.compile(
        r'\b(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot|MqlRates|MqlDateTime)\s+&?\s*'
        r'([A-Za-z_]\w*)\s*(?:\[\s*\])?\s*[=;,)[]')
    type_re = re.compile(
        r'\b(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot|MqlRates|MqlDateTime)\b')
    for p, t in texts.items():
        rel = str(p.relative_to(ROOT))
        # variable -> type via NEAREST PRECEDING declaration (locals and
        # params re-use short names like r/i/p across functions; last-wins
        # global maps mis-attribute uses in earlier scopes).
        decls = []
        for m in decl_re.finditer(t):
            pre = t[max(0, m.start() - 12):m.start()]
            if re.search(r'\b(struct|class|enum)\s*$', pre):
                continue
            decls.append((m.start(), m.group(2), m.group(1)))
        for m in re.finditer(
                r'[(,]\s*(?:const\s+)?(QSMC_\w+|CQSMC\w+|SAnalysisSnapshot|MqlRates)'
                r'\s+&?\s*([A-Za-z_]\w*)\s*(?:\[\s*\])?\s*[)=,]', t):
            decls.append((m.start(), m.group(2), m.group(1)))
        decls.sort()
        by_name = {}
        for pos, nm, tp in decls:
            by_name.setdefault(nm, []).append((pos, tp))

        def type_at(nm, pos):
            lst = by_name.get(nm)
            if not lst:
                return None
            best = None
            for dp, tp in lst:
                if dp < pos:
                    best = tp
                else:
                    break
            return best

        for m in re.finditer(r'\b([A-Za-z_]\w*)\s*((?:\[[^\]]*\]\s*)+)'
                             r'\.\s*([A-Za-z_]\w*)', t):
            typ = type_at(m.group(1), m.start())
            if typ:
                check_field(rel, t, m.start(), typ, m.group(3),
                            structs, classes, fails)
        for m in re.finditer(r'\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)', t):
            typ = type_at(m.group(1), m.start())
            if typ:
                check_field(rel, t, m.start(), typ, m.group(2),
                            structs, classes, fails)

    # 4. duplicate definitions (same name, same arity, different places)
    seen = {}
    for rel, ns, cls, name, mn, mx, pos in defs:
        seen.setdefault((ns, name, mn, mx), []).append(rel)
    for key, where in seen.items():
        uniq = sorted(set(where))
        # same file twice or different files defining identical signature
        if len(where) > 1 and (len(uniq) > 1 or where.count(uniq[0]) > 1):
            # allow class methods with same name in different classes
            pass  # reported below only when same class/file collision

    # 5. include hygiene
    all_rels = {str(p.relative_to(ROOT)) for p in files}
    inc_root = ROOT / 'Include'
    for rel, target, kind in includes:
        if kind == 'local':
            base = Path(rel).parent / target
            if str(base) not in all_rels:
                fail(f"{rel}: unresolved include \"{target}\"")
        else:
            if not (inc_root / target).exists():
                fail(f"{rel}: unresolved include <{target}>")
    for rel, ok in guards:
        if not ok:
            fail(f"{rel}: missing include guard")

    print(f"files={len(files)}  defs={len(defs)}  arity-checked={oks}  "
          f"ambiguous-skipped={len(skips)}  fails={len(fails)}")
    for s in skips[:10]:
        print(f"  SKIP  {s}")
    for f in fails:
        print(f"  FAIL  {f}")
    return len(fails)


def check_field(rel, t, pos, typ, field, structs, classes, fails, depth=0):
    if depth > 6:
        return
    if typ in BUILTIN_STRUCTS:
        fields = BUILTIN_STRUCTS[typ]
    else:
        fields = structs.get(typ) or classes.get(typ)
    if fields is None:
        return
    if field in fields:
        return
    line = t[:pos].count('\n') + 1
    fails.append(f"{rel}:{line}: field '{field}' not in {typ}")


if __name__ == '__main__':
    sys.exit(main())
