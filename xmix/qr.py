"""Ek kütüphane gerektirmeyen küçük QR kod üreticisi (bayt kipi, M hata düzeltme, sürüm 1-10).

Kumanda adresini telefonla okutmak için yeterli (sürüm 10-M: 213 bayta kadar).
"""
from __future__ import annotations

# sürüm: (blok başına EC kod sözcüğü, [(blok sayısı, blok başına veri kod sözcüğü), ...])  — M seviyesi
_BLOCKS = {
    1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]),
    5: (24, [(2, 43)]), 6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]), 10: (26, [(4, 43), (1, 44)]),
}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
          7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}

# GF(256) tabloları (ilkel polinom 0x11D)
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gmul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _rs_ec(data: list[int], n: int) -> list[int]:
    gen = [1]
    for i in range(n):
        gen = [a ^ _gmul(b, _EXP[i]) for a, b in zip(gen + [0], [0] + gen)]  # en yüksek derece başta
    rem = [0] * n
    for d in data:
        f = d ^ rem[0]
        rem = rem[1:] + [0]
        for j in range(n):
            rem[j] ^= _gmul(gen[j + 1], f)
    return rem


def _bch(value: int, poly: int, bits: int) -> int:
    v = value << bits
    plen = poly.bit_length()
    while v.bit_length() >= plen:
        v ^= poly << (v.bit_length() - plen)
    return (value << bits) | v


def _codewords(data: bytes, ver: int) -> list[int]:
    ec, groups = _BLOCKS[ver]
    cap = sum(c * n for c, n in groups)
    bits = []

    def put(v, n):
        bits.extend((v >> i) & 1 for i in range(n - 1, -1, -1))

    put(0b0100, 4)
    put(len(data), 8 if ver < 10 else 16)
    for b in data:
        put(b, 8)
    put(0, min(4, cap * 8 - len(bits)))
    while len(bits) % 8:
        bits.append(0)
    words = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0
    while len(words) < cap:
        words.append((0xEC, 0x11)[pad])
        pad ^= 1
    blocks, pos = [], 0
    for cnt, n in groups:
        for _ in range(cnt):
            blocks.append(words[pos:pos + n])
            pos += n
    ecs = [_rs_ec(b, ec) for b in blocks]
    out = []
    for i in range(max(len(b) for b in blocks)):
        out.extend(b[i] for b in blocks if i < len(b))
    for i in range(ec):
        out.extend(e[i] for e in ecs)
    return out


_MASKS = [
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
]


def _penalty(m: list[list[bool]]) -> int:
    n = len(m)
    score = 0
    for grid in (m, [list(col) for col in zip(*m)]):
        for row in grid:
            run = 1
            for i in range(1, n):
                if row[i] == row[i - 1]:
                    run += 1
                else:
                    if run >= 5:
                        score += run - 2
                    run = 1
            if run >= 5:
                score += run - 2
            s = "".join("1" if v else "0" for v in row)
            score += 40 * (s.count("10111010000") + s.count("00001011101"))
    for r in range(n - 1):
        for c in range(n - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    dark = sum(map(sum, m))
    score += 10 * (abs(dark * 20 - n * n * 10) // (n * n))
    return score


def encode(text: str) -> list[list[bool]]:
    """Metni QR matrisine çevirir (True = koyu modül). Sessiz kenar boşluğu eklenmez."""
    data = text.encode("utf-8")
    for ver in range(1, 11):
        cap = sum(c * n for c, n in _BLOCKS[ver][1])
        if len(data) + (2 if ver < 10 else 3) <= cap:
            break
    else:
        raise ValueError("QR: metin çok uzun")
    n = 17 + 4 * ver
    m = [[False] * n for _ in range(n)]
    fixed = [[False] * n for _ in range(n)]

    def setf(r, c, v):
        m[r][c] = v
        fixed[r][c] = True

    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < n and 0 <= cc < n:
                    on = 0 <= r <= 6 and 0 <= c <= 6 and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))
                    setf(rr, cc, on)
    for i in range(8, n - 8):
        setf(6, i, i % 2 == 0)
        setf(i, 6, i % 2 == 0)
    al = _ALIGN[ver]
    for r in al:
        for c in al:
            if (r, c) in ((al[0], al[0]), (al[0], al[-1]), (al[-1], al[0])):  # konum işaretleriyle çakışanlar
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    setf(r + dr, c + dc, max(abs(dr), abs(dc)) != 1)
    # biçim bilgisi alanlarını ayır
    for i in range(9):
        fixed[8][i] = fixed[i][8] = True
    for i in range(8):
        fixed[8][n - 1 - i] = fixed[n - 1 - i][8] = True
    setf(n - 8, 8, True)  # koyu modül
    if ver >= 7:
        vi = _bch(ver, 0x1F25, 12)
        for i in range(18):
            bit = bool((vi >> i) & 1)
            a, b = i // 3, n - 11 + i % 3
            setf(a, b, bit)
            setf(b, a, bit)

    words = _codewords(data, ver)
    bits = [(w >> i) & 1 for w in words for i in range(7, -1, -1)]
    idx = 0
    up = True
    c = n - 1
    while c > 0:
        if c == 6:
            c -= 1
        rows = range(n - 1, -1, -1) if up else range(n)
        for r in rows:
            for cc in (c, c - 1):
                if not fixed[r][cc]:
                    m[r][cc] = bool(bits[idx]) if idx < len(bits) else False
                    idx += 1
        up = not up
        c -= 2

    best = None
    for k, fn in enumerate(_MASKS):
        t = [row[:] for row in m]
        for r in range(n):
            for cc in range(n):
                if not fixed[r][cc] and fn(r, cc):
                    t[r][cc] = not t[r][cc]
        fmt = _bch((0b00 << 3) | k, 0x537, 10) ^ 0x5412  # 00 = M seviyesi
        fb = [bool((fmt >> i) & 1) for i in range(15)]
        for i in range(15):
            # birinci kopya (sol üst)
            if i < 6:
                t[i][8] = fb[i]
            elif i < 8:
                t[i + 1][8] = fb[i]
            else:
                t[8][14 - i if i > 8 else 7] = fb[i]
            # ikinci kopya (sağ üst / sol alt)
            if i < 8:
                t[8][n - 1 - i] = fb[i]
            else:
                t[n - 15 + i][8] = fb[i]
        t[n - 8][8] = True
        p = _penalty(t)
        if best is None or p < best[0]:
            best = (p, t)
    return best[1]
