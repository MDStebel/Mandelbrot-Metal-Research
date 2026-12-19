# Mandelbrot Metal 3.1 series — first-escape error map

This experiment compares a direct decimal calculation with actual Mac Metal output on a deliberately difficult boundary crop. The result applies to this grid and configuration. It does not estimate the error rate of a typical scene.

## Test conditions

The 513 × 257 grid has 131,841 samples. The center and reference parameter are both −2 + 0i. Integer offsets x = −256 through +256 increase to the right. Integer offsets y = −128 through +128 increase downward. Each sample is at c = (−2 + xh) + i(yh), where h is the binary64 value nearest 10⁻²⁰.

The independent calculation uses Python 3.12.16 Decimal at 80 and 160 significant decimal digits. It converts h exactly from binary64 before forming each coordinate in Decimal. Starting at z = 0, each iteration applies z ← z² + c, then checks whether the squared magnitude strictly exceeds 4. It records the one-based update of the first crossing or zero if none occurs through update 48. The two decimal computations agree on all these integer results. They use finite precision and do not provide certified error bounds.

The Metal host uses the public single-reference Infinity color path with deepMode = 2, single sampling, contrast 1, lighting off and a one-texel opaque white LUT. The anchor follows −2, 2, 2, … in CPU double-double arithmetic. It uploads four Float limbs per component and supplies the local origin and step as high/low Float pairs. The maximum iteration count and reference count are both set to the budget N for each dispatch. Each of the 48 budgets from 1 through 48 is a separate render. The host bypasses the usual app routing, slider, presentation, movie reference builder and encoder.

Each render returns only opaque white for a detected escape or opaque black otherwise. The reported Metal value is the smallest tested N that produced white. It is obtained from the unmodified kernel's output without observing any internal iteration counter. This comparison includes coordinate representation as well as iteration and bailout arithmetic. It does not isolate the source of every difference.

All runs used Apple M4 Max, macOS 27.3 build 26C62, Xcode 27.3 build 27C47, source commit 4788eca198ae75dbb7de05b1131193f0da543092. The working Xcode project version setting was 3.1.4 build 625. Two runtime compilations of the same source used Metal language version 3.0 with fast math and fast floating-point functions, then safe math and precise functions. The third run used the existing mm-render 1.0.0 preview metallib with its original compiler settings. A second invocation reproduced all 144 masks byte for byte on this Mac.

## Results

The fast source and preview agree on all 6,328,368 pixel-budget pairs. Once a pixel turned white, it remained white at higher budgets in each of the three runs. At N = 48, the two decimal calculations and all three Metal configurations agree everywhere. There are 131,584 detected escapes and 257 samples with no detected escape by 48. Those 257 samples lie on the real axis at x ≥ 0.

The first escape counts tell a different story. The preview and fast source detect 66,048 escapes 19 to 29 updates after the decimal calculation, covering x < 0 and x = 0 with y ≠ 0. All of those samples exceed radius 2 on the first update in the direct calculation. Two pixels at offsets (19, −1) and (19, +1) turn white at N = 36 instead of 37. The safe source detects these two at 37 and retains all 66,048 delays. The figure compares the preview with the 160-digit reference.

The constant white palette makes classification independent of color gradients. An escape-count difference can affect smooth coloring, but these outputs do not measure a change in a normal palette or in a finished image.

## Files and verification

- `summary.txt` records the comparisons. `metal2d.txt` and `reference2d.txt` preserve the run logs.
- Each `.bin` is a 513 × 257 row-major array of one unsigned byte per sample. Zero means no white response or no decimal escape by N = 48. Other bytes are one-based budgets or direct escape counts.
- Each `.bits` holds all 48 rendered masks in budget order. Each mask has 16,481 bytes. Sample i occupies bit i modulo 8 of byte floor(i/8), starting with the least significant bit. The final seven bits are zero padding. A one denotes an opaque white readback.
- `error-map.svg` and `error-map.png` show the full crop and a detail spanning x = −4 to +24 and y = −10 to +10. The raster uses 2 × 2 output pixels per sample in the overview and 24 × 24 in the detail.
- `input-sha256.txt` identifies the reviewed app files. `checksums.txt` identifies the supplied experiment files.

Inside the extracted folder, these commands verify the recorded data and recompute the summary using the Python standard library.

```sh
shasum -a 256 -c checksums.txt
python3 summarize.py
```

Use a separate copy of the scripts to rerun the calculations without changing the supplied results. Run the following from the extracted folder.

```sh
RUN=$(mktemp -d)
cp main.swift reference2d.py summarize.py draw_map.py "$RUN/"
python3 "$RUN/reference2d.py"
```

To regenerate the GPU results, change to the corresponding Mandelbrot Metal source checkout in the same terminal. This step requires Xcode, an actual Metal device, the reviewed source files and preview library. They are not included. The supplied masks can be analyzed independently of those dependencies.

```sh
xcrun swiftc -O -module-cache-path "$RUN/modules" -o "$RUN/probe2d" \
  MandelbrotMetal/MandelbrotUniforms.swift \
  MandelbrotMetal/DoubleDoublePrecisionMath.swift "$RUN/main.swift"
"$RUN/probe2d" "$RUN"
python3 "$RUN/summarize.py"
python3 "$RUN/draw_map.py"
```

The figure generator checks the recorded counts and offsets before drawing this particular comparison. If a new environment produces a different result, use the new summary and adjust the figure labels and categories before rendering. Optional PNG generation uses `node render.cjs` alongside the SVG with the Sharp package available.
