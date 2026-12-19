# Mandelbrot Metal 3 · Technical white paper · Revision 29b

The supplement accompanies Section 16.4 and Appendix C. It includes the measured results, test harnesses and portable example. The Mac tests use synthetic inputs to isolate specific arithmetic decisions. They do not measure live device performance. The application source and Mac preview library are separate inputs.

## Contents

- `precision-probes/` contains the one-dimensional tests, step counts and independent decimal calculations.
- `escape-map/` contains the two-dimensional experiment for Figure 16, including the 144 measured output masks. See the README in each directory for reproduction instructions and the distinction between kernel output and helper diagnostics.
- `Julia 9-16-2026.json` contains the schema 7 example from Appendix C. The palette name resolves to Fire & Ice.
- `figures/` contains the six new or revised graphics in print resolution. Figures 14 and 15 use the one-dimensional diagnostic results. Figure 17 uses the ten rows in Table 14.
