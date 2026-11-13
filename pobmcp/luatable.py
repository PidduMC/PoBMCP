"""Minimal parser for Lua table literals (e.g. PoB TreeData/<ver>/tree.lua) -> Python objects."""
import json, re, sys

def parse(src):
    i = src.index("{")
    n = len(src)

    def ws(i):
        while i < n:
            c = src[i]
            if c in " \t\r\n,;":
                i += 1
            elif src.startswith("--", i):
                j = src.find("\n", i)
                i = n if j < 0 else j + 1
            else:
                break
        return i

    def string(i):
        q = src[i]; i += 1; out = []
        while True:
            c = src[i]
            if c == "\\":
                nxt = src[i + 1]
                out.append({"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\"}.get(nxt, nxt))
                i += 2
            elif c == q:
                return "".join(out), i + 1
            else:
                out.append(c); i += 1

    num_re = re.compile(r"-?\d+(\.\d+)?([eE][-+]?\d+)?")

    def value(i):
        i = ws(i)
        c = src[i]
        if c == "{":
            return table(i)
        if c in "\"'":
            return string(i)
        if src.startswith("true", i): return True, i + 4
        if src.startswith("false", i): return False, i + 5
        if src.startswith("nil", i): return None, i + 3
        m = num_re.match(src, i)
        if m:
            t = m.group(0)
            return (float(t) if (m.group(1) or m.group(2)) else int(t)), m.end()
        raise ValueError(f"unexpected {src[i:i+40]!r} at {i}")

    def table(i):
        i += 1
        arr, obj = [], {}
        while True:
            i = ws(i)
            if src[i] == "}":
                i += 1
                break
            if src[i] == "[":
                k, i = value(i + 1)
                i = ws(i)
                assert src[i] == "]", src[i:i+20]
                i = ws(i + 1)
                assert src[i] == "=", src[i:i+20]
                v, i = value(i + 1)
                obj[k] = v
            else:
                m = re.compile(r"[A-Za-z_]\w*\s*=").match(src, i)
                if m and not src.startswith(("true", "false", "nil"), i):
                    k = m.group(0)[:-1].strip()
                    v, i = value(m.end())
                    obj[k] = v
                else:
                    v, i = value(i)
                    arr.append(v)
        if obj and arr:
            for idx, v in enumerate(arr, 1):
                obj[idx] = v
            return obj, i
        return (obj if obj else arr), i

    v, _ = table(i)
    return v

