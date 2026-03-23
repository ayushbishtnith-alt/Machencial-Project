# =============================================================================
# plotting.py
# -----------------------------------------------------------------------------
# All matplotlib visualisation functions.
# Each plot function accepts a pre-created Axes object so that layout
# (figure size, subplot grid) is controlled separately in generate_all_plots().
# =============================================================================

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec


# ---------------------------------------------------------------------------
# PLOT 1 — TORQUE DIAGRAM  T(x)
# ---------------------------------------------------------------------------

def plot_torque_diagram(x_arr, T_arr, shaft_length, torques, ax):
    """
    Internal torque variation along the shaft length.

    Shows:
      - Blue filled curve  →  T(x) internal torque
      - Orange dashed vlines → torque application points
      - Annotations        →  torque value at each load point

    Parameters
    ----------
    x_arr        : np.ndarray — positions along shaft (m)
    T_arr        : np.ndarray — internal torque at each position (N·m)
    shaft_length : float      — total shaft length (m), for annotation spacing
    torques      : list       — original load dicts for position markers
    ax           : Axes       — matplotlib axes object to draw on
    """
    ax.set_facecolor("#0d1117")

    # Shaded area under curve
    ax.fill_between(x_arr * 1e3, T_arr, alpha=0.20, color="#4f8ef7")

    # Main torque line
    ax.plot(x_arr * 1e3, T_arr,
            color="#4f8ef7", linewidth=2.5, label="T(x) — Internal Torque")

    # Zero reference line
    ax.axhline(0, color="#ffffff", linewidth=0.8, linestyle="--", alpha=0.35)

    # Mark each torque application point
    for t in torques:
        ax.axvline(t["position"] * 1e3,
                   color="#ff8a45", linewidth=1.4, linestyle=":", alpha=0.85)
        ax.annotate(
            f'T={t["value"]:.0f} N·m',
            xy=(t["position"] * 1e3, t["value"]),
            xytext=(t["position"] * 1e3 + shaft_length * 12, t["value"] * 0.8),
            color="#ff8a45", fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#ff8a45", lw=1.0)
        )

    ax.set_xlabel("Position along shaft  x  (mm)", color="#bbbbcc", fontsize=10)
    ax.set_ylabel("Internal Torque  T  (N·m)",     color="#bbbbcc", fontsize=10)
    ax.set_title("Torque Distribution  T(x)",
                 color="#ffffff", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#aaaaaa")
    ax.spines[:].set_color("#2a2a3e")
    ax.legend(facecolor="#1a1a2e", labelcolor="#cccccc", fontsize=9)
    ax.grid(True, color="#1e1e2e", linestyle="--", alpha=0.6)


# ---------------------------------------------------------------------------
# PLOT 2 — SHEAR STRESS vs RADIUS
# ---------------------------------------------------------------------------

def plot_shear_stress_vs_radius(r_arr, tau_arr, D, d, ax):
    """
    Shear stress profile τ(r) across the shaft cross-section.

    Regions:
      - Grey line   →  hollow core  (τ = 0)
      - Orange line →  material wall (τ = Tr/J, linear)
      - Dashed vlines at inner and outer radii

    Parameters
    ----------
    r_arr   : np.ndarray — radii from centre (m)
    tau_arr : np.ndarray — stress at each radius (Pa)
    D       : float      — outer diameter (m)
    d       : float      — inner diameter (m)
    ax      : Axes
    """
    R_inner = d / 2.0
    R_outer = D / 2.0

    ax.set_facecolor("#0d1117")

    # Hollow core (zero stress region)
    mask_hollow = r_arr < R_inner
    ax.plot(r_arr[mask_hollow] * 1e3, tau_arr[mask_hollow] / 1e6,
            color="#3a3a5a", linewidth=2.0, label="Hollow core  (τ = 0)")

    # Material wall (stress region)
    mask_wall = r_arr >= R_inner
    ax.plot(r_arr[mask_wall] * 1e3, tau_arr[mask_wall] / 1e6,
            color="#ff8a45", linewidth=2.5, label="Shaft wall  (τ = Tr/J)")
    ax.fill_between(r_arr[mask_wall] * 1e3, tau_arr[mask_wall] / 1e6,
                    alpha=0.20, color="#ff8a45")

    # Radius markers
    ax.axvline(R_inner * 1e3, color="#aaaaff", linewidth=1.2, linestyle="--",
               label=f"Inner radius  r = {R_inner*1e3:.1f} mm")
    ax.axvline(R_outer * 1e3, color="#ff4466", linewidth=1.2, linestyle="--",
               label=f"Outer radius  r = {R_outer*1e3:.1f} mm")

    ax.set_xlabel("Radius  r  (mm)",          color="#bbbbcc", fontsize=10)
    ax.set_ylabel("Shear Stress  τ  (MPa)",   color="#bbbbcc", fontsize=10)
    ax.set_title("Shear Stress Distribution  τ(r)",
                 color="#ffffff", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#aaaaaa")
    ax.spines[:].set_color("#2a2a3e")
    ax.legend(facecolor="#1a1a2e", labelcolor="#cccccc", fontsize=8)
    ax.grid(True, color="#1e1e2e", linestyle="--", alpha=0.6)


# ---------------------------------------------------------------------------
# PLOT 3 — 2D CROSS-SECTION STRESS HEATMAP
# ---------------------------------------------------------------------------

def plot_cross_section_heatmap(D, d, J, T_max, ax):
    """
    2D colour map of shear stress intensity across the circular cross-section.

    Uses np.meshgrid to evaluate τ = Tr/J at every pixel.
    Points outside the shaft or inside the hollow are set to NaN
    so matplotlib renders them as transparent (background colour shows).

    Parameters
    ----------
    D     : float — outer diameter (m)
    d     : float — inner diameter (m)
    J     : float — polar moment of inertia (m⁴)
    T_max : float — peak torque (N·m)
    ax    : Axes
    """
    R_outer = D / 2.0
    R_inner = d / 2.0
    n       = 300  # grid resolution — increase for sharper image

    # Build 2D coordinate grid in the y-z plane
    y, z    = np.meshgrid(
        np.linspace(-R_outer, R_outer, n),
        np.linspace(-R_outer, R_outer, n)
    )
    r_grid  = np.sqrt(y**2 + z**2)

    # Apply τ = Tr/J only in the material wall; NaN elsewhere
    tau_grid = np.where(
        (r_grid >= R_inner) & (r_grid <= R_outer),
        abs(T_max) * r_grid / J / 1e6,   # convert Pa → MPa for colour scale
        np.nan
    )

    ax.set_facecolor("#0d1117")

    # Render the heatmap (inferno = black → purple → orange → yellow)
    im = ax.imshow(
        tau_grid, origin="lower",
        extent=[-R_outer * 1e3, R_outer * 1e3,
                -R_outer * 1e3, R_outer * 1e3],
        cmap="inferno", aspect="equal"
    )

    # Draw boundary circles
    theta = np.linspace(0, 2 * np.pi, 360)
    ax.plot(R_outer * 1e3 * np.cos(theta),
            R_outer * 1e3 * np.sin(theta), "w-", linewidth=1.5)
    ax.plot(R_inner * 1e3 * np.cos(theta),
            R_inner * 1e3 * np.sin(theta), "w--", linewidth=1.0, alpha=0.55)

    plt.colorbar(im, ax=ax, label="τ  (MPa)", fraction=0.046, pad=0.04)
    ax.set_xlabel("y  (mm)", color="#bbbbcc", fontsize=10)
    ax.set_ylabel("z  (mm)", color="#bbbbcc", fontsize=10)
    ax.set_title("Cross-Section Stress Heatmap",
                 color="#ffffff", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#aaaaaa")
    ax.spines[:].set_color("#2a2a3e")


# ---------------------------------------------------------------------------
# PLOT 4 — CUMULATIVE ANGLE OF TWIST  φ(x)
# ---------------------------------------------------------------------------

def plot_angle_of_twist_profile(x_arr, T_arr, G, J, ax):
    """
    Cumulative angle of twist φ(x) along the shaft.

    φ(x) = ∫₀ˣ  T(x') / (G·J)  dx'

    Implemented with np.cumsum() (numerical trapezoidal-like integration).

    Parameters
    ----------
    x_arr : np.ndarray — positions along shaft (m)
    T_arr : np.ndarray — internal torque at each position (N·m)
    G     : float      — shear modulus (Pa)
    J     : float      — polar moment of inertia (m⁴)
    ax    : Axes
    """
    dx      = x_arr[1] - x_arr[0]              # uniform step size (m)
    phi_arr = np.cumsum(T_arr / (G * J)) * dx   # running integral
    phi_deg = np.degrees(phi_arr)               # convert rad → degrees

    ax.set_facecolor("#0d1117")
    ax.fill_between(x_arr * 1e3, phi_deg, alpha=0.20, color="#a8ff78")
    ax.plot(x_arr * 1e3, phi_deg,
            color="#a8ff78", linewidth=2.5, label="φ(x) — Twist angle")
    ax.axhline(0, color="#ffffff", linewidth=0.8, linestyle="--", alpha=0.35)

    ax.set_xlabel("Position along shaft  x  (mm)", color="#bbbbcc", fontsize=10)
    ax.set_ylabel("Angle of Twist  φ  (degrees)",  color="#bbbbcc", fontsize=10)
    ax.set_title("Cumulative Angle of Twist  φ(x)",
                 color="#ffffff", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#aaaaaa")
    ax.spines[:].set_color("#2a2a3e")
    ax.legend(facecolor="#1a1a2e", labelcolor="#cccccc", fontsize=9)
    ax.grid(True, color="#1e1e2e", linestyle="--", alpha=0.6)


# ---------------------------------------------------------------------------
# MASTER PLOT FUNCTION
# ---------------------------------------------------------------------------

def generate_all_plots(params, results):
    """
    Create a 2×2 figure containing all four diagnostic plots and save to PNG.

    Layout
    ------
    [Torque diagram]     [Stress vs radius]
    [Heatmap]            [Angle of twist]

    Parameters
    ----------
    params  : dict — shaft inputs  (from inputs.get_shaft_inputs)
    results : dict — computed values (from calculations.run_analysis)
    """
    plt.style.use("dark_background")

    fig = plt.figure(figsize=(16, 11), facecolor="#0a0a14")
    fig.suptitle(
        f"Torsional Analysis  |  Material: {params['material']}  |  "
        f"D = {params['D']*1e3:.1f} mm   "
        f"d = {params['d']*1e3:.1f} mm   "
        f"L = {params['L']*1e3:.1f} mm",
        fontsize=13, color="#ffffff", fontweight="bold", y=0.98
    )

    # 2×2 subplot grid with controlled spacing
    gs  = gridspec.GridSpec(2, 2, figure=fig, hspace=0.40, wspace=0.30)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])

    plot_torque_diagram(
        results["x_arr"], results["T_arr"],
        params["L"], params["torques"], ax1
    )
    plot_shear_stress_vs_radius(
        results["r_arr"], results["tau_arr"],
        params["D"], params["d"], ax2
    )
    plot_cross_section_heatmap(
        params["D"], params["d"],
        results["J"], results["T_max"], ax3
    )
    plot_angle_of_twist_profile(
        results["x_arr"], results["T_arr"],
        params["G"], results["J"], ax4
    )

    out_path = "torsion_analysis_plots.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="#0a0a14")
    print(f"\n  ✔  Plots saved → {out_path}")
    plt.show()