"""Minimal stdlib PDF text extractor (FlateDecode content streams; literal-string Tj/TJ operators).
Used only to read a locally saved research paper; output is approximate (no layout, ligatures may be lost).
Usage: python -I src/tools/pdf_text_stdlib.py in.pdf out.txt
"""
import re
import sys
import zlib

ESC = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12, ord("("): 40, ord(")"): 41, 0x5C: 0x5C}
LIT = rb"\((?:[^\\()]|\\.|\((?:[^\\()]|\\.)*\))*\)"          # PDF literal string with one level of nested parens
OPS = re.compile(rb"\[((?:" + LIT + rb"|[^\]])*)\]\s*TJ|(" + LIT + rb")\s*Tj|(T\*|Td|TD|Tm|')", re.S)


def unescape(s):
    s = s[1:-1]
    out = bytearray(); i = 0
    while i < len(s):
        c = s[i]
        if c == 0x5C and i + 1 < len(s):
            n = s[i + 1]
            if n in ESC:
                out.append(ESC[n]); i += 2; continue
            if 48 <= n <= 55:
                j = i + 1; v = ""
                while j < len(s) and len(v) < 3 and 48 <= s[j] <= 55:
                    v += chr(s[j]); j += 1
                out.append(int(v, 8) & 255); i = j; continue
            i += 2; continue
        out.append(c); i += 1
    return out.decode("latin-1")


def text_of(content):
    parts = []
    for m in OPS.finditer(content):
        if m.group(1) is not None:
            seg = ""
            for sm in re.finditer(LIT + rb"|(-?\d+\.?\d*)", m.group(1), re.S):
                if sm.group(1) is not None:
                    if float(sm.group(1)) < -200:
                        seg += " "
                else:
                    seg += unescape(sm.group(0))
            parts.append(seg)
        elif m.group(2) is not None:
            parts.append(unescape(m.group(2)))
        else:
            parts.append("\n" if m.group(3) in (b"T*", b"'", b"Tm") else " ")
    return "".join(parts)


def main(src, dst):
    b = open(src, "rb").read()
    out = []
    for s in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", b, re.S):
        try:
            d = zlib.decompress(s)
        except Exception:
            continue
        if b"BT" in d and (b"Tj" in d or b"TJ" in d):
            out.append(text_of(d))
    open(dst, "w", encoding="utf-8").write("\n\n=====\n\n".join(out))
    print(len(out), "text streams")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
