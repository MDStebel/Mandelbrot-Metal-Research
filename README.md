# Mandelbrot Metal 3 Technical White Paper

**Michael Stebel**  
Founder & Principal Engineer, Mandelbrot Metal  
Revision 29e, December 18, 2026 · [DOI 10.5281/zenodo.25423137](https://doi.org/10.5281/zenodo.25423137)

[Read the paper (PDF, 1.8 MB)](Mandelbrot-Metal-3-Technical-White-Paper-29e-Compressed.pdf) · [Full-resolution PDF (119 MB)](https://github.com/MDStebel/Mandelbrot-Metal-Research/releases/download/29e/Mandelbrot-Metal-3-Technical-White-Paper-29e.pdf) · [Download the supplement (ZIP, 1.3 MB)](Mandelbrot-Metal-29b-Supplement.zip)

How can two renderers agree on every black or white pixel in an image and still disagree on when half the orbits escaped?

This paper follows a pixel through the Mandelbrot Metal 3.1 renderer, from the spacing of neighboring samples to the final escape test. It covers CPU reference orbits, Metal perturbation, quad-single replay, rebasing, smooth coloring, relief lighting and export. The reference calculations and recorded GPU output for the precision experiments are included here.

## Two results to look for

- **Following a pixel beyond its reference.** A reference ended after 991 updates. A nearby pixel first showed escape at update 1,062, in agreement with direct calculations at 80 and 160 decimal digits. A separate diagnostic run recorded 73 rebases. See Figure 14 on page 41.
- **Detecting an escape late.** At the real parameter −2 − 10⁻²⁰, the orbit is already outside radius 2 after one update. Rounding at the final comparison delayed detection until update 24 in the Mac test. See Figure 15 on page 42.

![Figure 16. The Mac preview detected 66,048 escapes late and two early on a grid centered at minus two.](supplement/figures/Figure-16.png)

Figure 16 compares the first detected escape on a 513 × 257 grid with a direct decimal calculation. At a budget of 48, both methods detected 131,584 escapes and left the same 257 samples unresolved. The earlier differences can still affect smooth color. This deliberately difficult crop measures one region on an M4 Max. It cannot establish a typical error rate for mobile rendering.

## Reproduce the comparison

Download the [verification script](verify_grid.py) and [original ZIP](Mandelbrot-Metal-29b-Supplement.zip) into the same directory, or clone this repository. From that directory, run the following command with Python 3.8 or later.

```sh
python3 verify_grid.py Mandelbrot-Metal-29b-Supplement.zip --recompute
```

The script uses only the Python standard library. It checks the ZIP digest, computes the two decimal grids independently of the GPU, and recovers the first detected escape for each sample from 144 recorded black-and-white images. Omit `--recompute` for a quick check against the stored decimal grids. [Expected output](verification.txt)

| Metal configuration | Earlier | Same update | Later | No detection by 48 |
|---|---:|---:|---:|---:|
| Packaged Mac preview | 2 | 65,534 | 66,048 | 257 |
| Fast math | 2 | 65,534 | 66,048 | 257 |
| Safe math | 0 | 65,536 | 66,048 | 257 |

These counts use one-based updates. The script reads the recorded masks without executing code from the ZIP. To rerun the original GPU experiments, consult the [test conditions and required inputs](supplement/escape-map/README.md). Those runs require the matching application source, preview library, Xcode and Metal hardware. This repository contains the measurement harnesses and data. The application source remains private.

## Reading guide

| Topic | Revision 29e | Supporting material |
|---|---|---|
| Representation and recovery | Sections 6–8, pp. 14–19 | [Interactive pixel spacing](https://mandelbrot-metal.com/perturbation-rendering#spacing) |
| Camera paths and movies | Section 13, starting on p. 29 | [Mac command-line renderer](https://github.com/MDStebel/Mandelbrot-Metal-Mac-Renderer-1.0.0-preview) |
| Mac precision experiments | Section 16.4, pp. 40–43 | [Real-axis probes](supplement/precision-probes/) and [grid experiment](supplement/escape-map/) |
| Physical-device benchmark | Section 16.5, pp. 43–45 | [Figure 17](supplement/figures/Figure-17.png) |
| Reproduction inputs | Appendix E, p. 52 | [Source file checksums](supplement/escape-map/input-sha256.txt) |

The [online reader](https://mandelbrot-metal.com/the-tech-in-the-app) tracks the current edition. The [29e release](https://github.com/MDStebel/Mandelbrot-Metal-Research/releases/tag/29e) preserves both original PDFs and the original companion ZIP. The archive retains the 29b name used in Appendix E. The [supplement directory](supplement/) contains the same files unpacked for browsing. The verification script and its output are additions to this repository.

## Citation

Stebel, Michael. *Mandelbrot Metal 3 Technical White Paper*. Revision 29e. Mandelbrot Metal, December 18, 2026. [https://doi.org/10.5281/zenodo.25423137](https://doi.org/10.5281/zenodo.25423137) · [GitHub release](https://github.com/MDStebel/Mandelbrot-Metal-Research/releases/tag/29e).

To verify the three release downloads, place them and [SHA256SUMS](SHA256SUMS) together and run `shasum -a 256 -c SHA256SUMS` on macOS.

## Reuse

The author has released both PDF editions and the original supplement under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The PDFs retain their original copyright notice. See the [license and attribution details](LICENSE.md) for the scope of this grant.
