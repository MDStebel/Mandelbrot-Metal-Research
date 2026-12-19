#!/usr/bin/env python3
"""Check the Figure 16 experiment directly from the published supplement, using Python 3.8+."""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

W, H, N = 513, 257, 48
SIZE = W * H
STRIDE = (SIZE + 7) // 8
DIGEST = "84267b12e665797edcdd11bb7e1443fb39e9cbddb9a09ba694272564800fc3dc"


def require(ok, message):
    if not ok:
        raise SystemExit("Check failed: " + message)


def decimal_grid(digits):
    """Convert the measured binary64 step before adding the reference coordinate."""
    with localcontext() as ctx:
        ctx.prec = digits
        step = Decimal.from_float(1e-20)
        real = [step * (x - W // 2) - 2 for x in range(W)]
        grid = bytearray(SIZE)
        for y in range(H):
            ci = step * (y - H // 2)
            for x, cr in enumerate(real):
                a, b = cr, ci  # z1, since z0 = 0
                for k in range(1, N + 1):
                    aa, bb = a * a, b * b
                    if aa + bb > 4:
                        grid[y * W + x] = k
                        break
                    a, b = aa - bb + cr, 2 * a * b + ci
        return grid


def first_white(raw):
    """Locate each first white pixel from the 48 independent masks, LSB first."""
    require(len(raw) == N * STRIDE, "incorrect mask length")
    counts = bytearray(SIZE)
    previous = bytes(STRIDE)
    for k in range(1, N + 1):
        current = raw[(k - 1) * STRIDE:k * STRIDE]
        require(current[-1] <= 1, "nonzero padding bits")
        for j, (old, new) in enumerate(zip(previous, current)):
            if old == new:
                continue
            require(old & ~new == 0, f"white reverted to black at budget {k}")
            for bit in range(8):
                if (old ^ new) & (1 << bit):
                    counts[j * 8 + bit] = k
        previous = current
    return counts


def verify(path, recompute):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == DIGEST, "expected the original 29b ZIP linked in Appendix E")
    with ZipFile(BytesIO(data)) as archive:
        def read(name):
            return archive.read("escape-map/" + name)

        ref = read("decimal160.bin")
        require(len(ref) == SIZE and max(ref) <= N, "invalid reference grid")
        require(ref == read("decimal80.bin"), "decimal grids disagree")
        if recompute:
            for digits in (80, 160):
                require(decimal_grid(digits) == ref, f"recomputation at {digits} digits")
            print("Recomputed both Decimal grids. Both match the archive.")
        print(f"{W} x {H} grid, {SIZE:,} samples, budgets 1 to {N}")
        print("First white budget compared with the direct Decimal escape update")
        print("             Early      Same      Late     No escape by 48")
        for mode in ("preview", "fast", "safe"):
            counts = first_white(read(mode + ".bits"))
            require(counts == read(mode + ".bin"), f"{mode} first-white grid")
            require(all(bool(a) == bool(b) for a, b in zip(counts, ref)), f"{mode} final mask")
            delta = Counter(a - b for a, b in zip(counts, ref) if b)
            early = sum(n for k, n in delta.items() if k < 0)
            late = sum(n for k, n in delta.items() if k > 0)
            print(f"{mode:<9}{early:>9,}{delta[0]:>10,}{late:>10,}{counts.count(0):>19,}")
        require(read("fast.bits") == read("preview.bits"), "fast and preview masks disagree")
        print(f"All {3*N} masks verified. The fast and preview masks are identical.")
        print(f"At budget {N}, all three modes match the reference at every sample.")
        print("This checks recorded GPU output. No Metal kernel was run.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="path to Mandelbrot-Metal-29b-Supplement.zip")
    parser.add_argument("--recompute", action="store_true", help="also repeat both Decimal calculations")
    args = parser.parse_args()
    verify(args.archive, args.recompute)
