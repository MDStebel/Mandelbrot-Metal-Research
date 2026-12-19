# Mandelbrot Metal precision probes

This folder preserves the Mac test and the independent real-axis calculation described in the draft 29a review. This is a diagnostic supplement. No app files or executables are included. The Swift probe reads the existing source tree and the precompiled Mac renderer 1.0.0 preview library.

## Reading the results

- `reference-results.txt` gives **one-based** first-escape counts from two direct decimal calculations. A missing escape within the budget is shown as None. The decimal run constructs the coordinate from the two binary64 inputs before addition at the selected precision. The exact-decimal −2 case is also shown separately.
- `metal-observations.txt` shows helper results followed by the two unmodified kernel outputs. Each header gives the reference anchor, spacing, budget N and reference length. Every test uses a one-row grid. The first number on a data line is the column. The input is the real anchor plus dC.
- `fast` and `qs` report the **zero-based** return value and the terminal real component. −1 requests another method. A return equal to N indicates the budget ran out. The fast helper can return a smaller nonnegative reference length with a still-bounded terminal value. Test the magnitude before interpreting the index.
- `counted` is a second copy of the QS perturbation helper with two counters. `rebases` is the count and `first` is the number of completed updates at the first rebase, or 0 if none occurred. This diagnostic is compiled separately from the untouched kernel. `directQS` and `dd2` are forced controls. All helpers are called independently, including branches that a given pixel would skip.
- `kernel` is the result from the original shader source compiled without the diagnostic wrapper. `packaged` uses the existing Mac preview metallib. An all-white one-texel LUT, one sample and lighting off make ffffffff a detected escape and ff000000 an unresolved finite-budget sample in these small tests.
- `safe false` requests fast arithmetic and fast FP32 functions. `safe true` requests safe arithmetic and precise functions. This changes the runtime compilations. The packaged library is identical in both loops.

## Reproduction

Run the Python reference anywhere with Python 3. The Swift test uses an Apple silicon Mac with Metal and the Mandelbrot Metal checkout. The review used Xcode 27.3, macOS 27.3, Apple M4 Max, the 3.1.3 source commit 4788eca with a local version setting of 3.1.4, and the Mac 1.0.0 preview in the checkout. These steps use no simulator or production app data. The legacy dd2 control uses an absolute origin formed in binary64, while the Infinity inputs use relative offsets. The real-axis DD reference has zero imaginary component throughout.

From the root of the checkout, set PROBES to the extracted folder before running the following commands.

```sh
python3 "$PROBES/reference.py"
BUILD_DIR="$(mktemp -d)"
swiftc -O -module-cache-path "$BUILD_DIR/modules" -o "$BUILD_DIR/review" \
  MandelbrotMetal/MandelbrotUniforms.swift \
  MandelbrotMetal/DoubleDoublePrecisionMath.swift "$PROBES/main.swift"
"$BUILD_DIR/review"
```

For a different source revision, check the uniform layout and the names used by the instrumented copy before interpreting results. The diagnostic assumes the reviewed shader. The readback is forced Infinity with synthetic uniforms and a CPU-generated DD reference. Even though one kernel uses the precompiled Mac library, neither run exercises the app's live selection rules or the movie host's fixed-point generator. There are no device-wide accuracy or timing claims.

## Source identities

SHA-256 of the inputs used in the review

```text
5d018b88162c67a66dceb9db54539f46c6bf4d1653f471cdbbfbd9879d2679ea  MandelbrotMetal/Mandelbrot.metal
a6f4b9a1f63a16e2a6a74f16737c263f6d6c2cc206a8149bab49a0cff557cee0  MandelbrotMetal/DoubleDoublePrecisionMath.swift
6235896c0c22fad4208199e0121d8a56c2bbad810d88f93df4377edc4a1aae56  MandelbrotMetal/MandelbrotUniforms.swift
e69a93699a81a35f3c16839e3d800f582c7562153b7dd901cf363b07b84638b2  MacRenderer/Mandelbrot-Metal-Mac-Renderer-1.0.0-preview/MandelbrotMetalRenderer_FractalRenderCore.bundle/Contents/Resources/Resources/Mandelbrot.metallib
```
