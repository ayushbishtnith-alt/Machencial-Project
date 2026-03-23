# =============================================================================
# outputs.py
# -----------------------------------------------------------------------------
# All output and reporting functions:
#   - print_summary()   — formatted terminal output
#   - export_to_txt()   — plain-text results file
# =============================================================================

import datetime


# ---------------------------------------------------------------------------
# TERMINAL SUMMARY
# ---------------------------------------------------------------------------

def print_summary(params, results):
    """
    Print a formatted engineering results summary to the terminal.

    Uses Python f-string alignment codes:
      :<35  →  left-align in a 35-character field
      :>10  →  right-align in a 10-character field
      .4f   →  4 decimal places

    Parameters
    ----------
    params  : dict — shaft input parameters
    results : dict — computed engineering values
    """
    W = 64   # total line width
    eq = "=" * W
    da = "─" * W

    print("\n" + eq)
    print("   TORSIONAL SHEAR STRESS ANALYSIS — RESULTS SUMMARY")
    print(eq)

    # ── Geometry ──────────────────────────────────────────────────────────
    print(f"\n  {'SHAFT GEOMETRY':}")
    print(da)
    print(f"  {'Outer Diameter  D':<35} {params['D']*1e3:>10.4f}  mm")
    print(f"  {'Inner Diameter  d':<35} {params['d']*1e3:>10.4f}  mm")
    print(f"  {'Wall Thickness  t = (D−d)/2':<35}"
          f" {(params['D']-params['d'])/2*1e3:>10.4f}  mm")
    print(f"  {'Shaft Length  L':<35} {params['L']*1e3:>10.4f}  mm")
    print(f"  {'Material':<35} {params['material']:>14}")
    print(f"  {'Shear Modulus  G':<35} {params['G']/1e9:>10.2f}  GPa")

    # ── Cross-Section Properties ───────────────────────────────────────────
    print(f"\n  {'CROSS-SECTION PROPERTIES':}")
    print(da)
    print(f"  {'Polar Moment of Inertia  J':<35}"
          f" {results['J']*1e12:>10.4f}  mm⁴")
    print(f"  {'  (SI units)':<35}"
          f" {results['J']:>14.4e}  m⁴")

    # ── Applied Loads ──────────────────────────────────────────────────────
    print(f"\n  {'APPLIED TORQUE LOADS':}")
    print(da)
    for i, t in enumerate(params["torques"]):
        print(f"  Load #{i+1}: "
              f"Position = {t['position']*1e3:>7.1f} mm  |  "
              f"T = {t['value']:>+10.2f} N·m")

    # ── Stress Results ─────────────────────────────────────────────────────
    print(f"\n  {'STRESS RESULTS':}")
    print(da)
    print(f"  {'Max Internal Torque  |T|_max':<35}"
          f" {abs(results['T_max']):>10.4f}  N·m")
    print(f"  {'Max Shear Stress  τ_max':<35}"
          f" {results['tau_max']/1e6:>10.4f}  MPa")
    print(f"  {'Shear Stress at Inner Wall':<35}"
          f" {results['tau_inner']/1e6:>10.4f}  MPa")

    # ── Deformation ────────────────────────────────────────────────────────
    print(f"\n  {'DEFORMATION':}")
    print(da)
    print(f"  {'Angle of Twist  φ':<35}"
          f" {results['phi_rad']:>10.6f}  rad")
    print(f"  {'Angle of Twist  φ':<35}"
          f" {results['phi_deg']:>10.4f}  °")

    print("\n" + eq + "\n")


# ---------------------------------------------------------------------------
# TEXT FILE EXPORT
# ---------------------------------------------------------------------------

def export_to_txt(params, results, filename="torsion_results.txt"):
    """
    Write a complete results report to a plain-text file.

    Uses only Python built-ins (open, str.join) — no external libraries.
    Adds a timestamp so multiple runs produce traceable output files.

    Parameters
    ----------
    params   : dict — shaft input parameters
    results  : dict — computed engineering values
    filename : str  — output filename (default: torsion_results.txt)
    """
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
    W  = 62
    eq = "=" * W
    da = "-" * W

    lines = [
        eq,
        "  TORSIONAL SHEAR STRESS ANALYSIS — EXPORTED RESULTS",
        f"  Generated on: {timestamp}",
        eq,
        "",
        "  SHAFT GEOMETRY",
        da,
        f"  Outer Diameter  D       : {params['D']*1e3:.4f}  mm",
        f"  Inner Diameter  d       : {params['d']*1e3:.4f}  mm",
        f"  Wall Thickness  t       : {(params['D']-params['d'])/2*1e3:.4f}  mm",
        f"  Shaft Length    L       : {params['L']*1e3:.4f}  mm",
        f"  Material                : {params['material']}",
        f"  Shear Modulus   G       : {params['G']/1e9:.2f}  GPa",
        "",
        "  TORQUE LOADS",
        da,
    ]

    for i, t in enumerate(params["torques"]):
        lines.append(
            f"  Load #{i+1}: "
            f"pos = {t['position']*1e3:.1f} mm  |  "
            f"T = {t['value']:+.2f} N·m"
        )

    lines += [
        "",
        "  COMPUTED RESULTS",
        da,
        f"  Polar Moment of Inertia : {results['J']:.6e}  m⁴",
        f"                          = {results['J']*1e12:.4f}  mm⁴",
        f"  Max Internal Torque     : {abs(results['T_max']):.4f}  N·m",
        f"  Max Shear Stress τ_max  : {results['tau_max']/1e6:.4f}  MPa",
        f"  Shear Stress at Inner r : {results['tau_inner']/1e6:.4f}  MPa",
        f"  Angle of Twist          : {results['phi_rad']:.6f}  rad",
        f"                          : {results['phi_deg']:.4f}  degrees",
        "",
        "  FORMULAS USED",
        da,
        "  J        = pi/32  * (D^4 - d^4)",
        "  tau      = T * r / J",
        "  tau_max  = T * (D/2) / J",
        "  phi      = T * L / (G * J)",
        "",
        eq,
    ]

    with open(filename, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"  ✔  Results exported → {filename}")