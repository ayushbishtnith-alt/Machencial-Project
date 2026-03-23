# =============================================================================
# calculations.py
# -----------------------------------------------------------------------------
# Pure engineering calculation functions for torsional shear stress analysis.
# No I/O, no plotting — only maths.  Every function is independently testable.
#
# Torsion Theory (Saint-Venant):
#   J     = π/32 · (D⁴ − d⁴)      Polar moment of inertia
#   τ     = T · r / J               Shear stress at radius r
#   τ_max = T · (D/2) / J           Max shear stress (outer fibre)
#   φ     = T · L / (G · J)         Angle of twist
# =============================================================================

import numpy as np


# ---------------------------------------------------------------------------
# 1.  POLAR MOMENT OF INERTIA
# ---------------------------------------------------------------------------

def compute_polar_moment(D, d):
    """
    Polar Moment of Inertia for a hollow circular cross-section.

    Formula:  J = π/32 · (D⁴ - d⁴)

    Parameters
    ----------
    D : float  — outer diameter (metres)
    d : float  — inner diameter (metres)

    Returns
    -------
    J : float  — polar moment of inertia (m⁴)

    Raises
    ------
    ValueError  if d >= D (invalid hollow geometry)
    """
    if d >= D:
        raise ValueError(
            f"Inner diameter d={d*1e3:.2f} mm must be less than "
            f"outer diameter D={D*1e3:.2f} mm."
        )
    J = (np.pi / 32.0) * (D**4 - d**4)
    return J


# ---------------------------------------------------------------------------
# 2.  INTERNAL TORQUE DISTRIBUTION  T(x)
# ---------------------------------------------------------------------------

def compute_internal_torque(shaft_length, torques, n_points=500):
    """
    Build the internal torque diagram T(x) using the method of sections.

    At any cross-section x, the internal torque equals the algebraic sum
    of all external torques applied strictly to the LEFT of that section.

    Sign convention
    ---------------
    Positive torque  →  clockwise when viewed from the positive x-direction.
    Negative torque  →  counter-clockwise.

    Parameters
    ----------
    shaft_length : float
        Total shaft length (m).
    torques : list of dict
        Each entry: {"position": float (m), "value": float (N·m)}.
        Must be sorted by position (ascending) before calling.
    n_points : int
        Number of sample points along the shaft (default 500).

    Returns
    -------
    x_arr : np.ndarray  shape (n_points,)  — positions along shaft (m)
    T_arr : np.ndarray  shape (n_points,)  — internal torque at each x (N·m)
    """
    x_arr = np.linspace(0.0, shaft_length, n_points)
    T_arr = np.zeros(n_points)

    for i, x in enumerate(x_arr):
        # Equilibrium: sum torques to the left of section x
        T_internal = 0.0
        for t in torques:
            if t["position"] <= x:
                T_internal += t["value"]
        T_arr[i] = T_internal

    return x_arr, T_arr


# ---------------------------------------------------------------------------
# 3.  SHEAR STRESS DISTRIBUTION  τ(r)
# ---------------------------------------------------------------------------

def compute_shear_stress_distribution(D, d, J, T_max, n_points=400):
    """
    Radial shear stress distribution across the cross-section diameter.

    Stress is ZERO inside the hollow core (r < d/2) — no material there.
    Stress rises LINEARLY from the inner wall to the outer surface.

    Parameters
    ----------
    D       : float  — outer diameter (m)
    d       : float  — inner diameter (m)
    J       : float  — polar moment of inertia (m⁴)
    T_max   : float  — peak internal torque magnitude (N·m)
    n_points: int    — number of radial sample points

    Returns
    -------
    r_arr   : np.ndarray  — radii from centreline to outer surface (m)
    tau_arr : np.ndarray  — shear stress at each radius (Pa)
    """
    R_outer = D / 2.0
    R_inner = d / 2.0

    r_arr   = np.linspace(0.0, R_outer, n_points)
    tau_arr = np.zeros(n_points)

    for i, r in enumerate(r_arr):
        if r >= R_inner:                        # only in material wall
            tau_arr[i] = abs(T_max) * r / J    # τ = Tr / J

    return r_arr, tau_arr


# ---------------------------------------------------------------------------
# 4.  MAXIMUM SHEAR STRESS
# ---------------------------------------------------------------------------

def compute_max_shear_stress(D, J, T_max):
    """
    Maximum shear stress at the outermost fibre  (r = D/2).

    Formula:  τ_max = T · (D/2) / J

    Parameters
    ----------
    D     : float — outer diameter (m)
    J     : float — polar moment of inertia (m⁴)
    T_max : float — peak torque (N·m); sign is handled via abs()

    Returns
    -------
    tau_max : float — maximum shear stress (Pa)
    """
    tau_max = abs(T_max) * (D / 2.0) / J
    return tau_max


# ---------------------------------------------------------------------------
# 5.  ANGLE OF TWIST
# ---------------------------------------------------------------------------

def compute_angle_of_twist(T_max, shaft_length, G, J):
    """
    Total angle of twist for a uniform shaft under constant torque.

    Formula:  φ = T · L / (G · J)

    G·J  is the torsional rigidity of the cross-section.
    A stiffer material (higher G) or a larger shaft (higher J) twists less.

    Parameters
    ----------
    T_max        : float — applied torque (N·m)
    shaft_length : float — shaft length (m)
    G            : float — shear modulus of material (Pa)
    J            : float — polar moment of inertia (m⁴)

    Returns
    -------
    phi_rad : float — angle of twist in radians
    phi_deg : float — angle of twist in degrees
    """
    phi_rad = (T_max * shaft_length) / (G * J)
    phi_deg = np.degrees(phi_rad)
    return phi_rad, phi_deg


# ---------------------------------------------------------------------------
# 6.  PEAK TORQUE FINDER
# ---------------------------------------------------------------------------

def find_peak_torque(T_arr):
    """
    Find the signed torque value with the largest absolute magnitude.

    Uses np.argmax(np.abs(T_arr)) so that a large negative torque is
    correctly identified as the peak when its magnitude exceeds all
    positive values.

    Parameters
    ----------
    T_arr : np.ndarray — internal torque array (N·m)

    Returns
    -------
    T_max : float — peak torque (signed, N·m)
    """
    idx   = np.argmax(np.abs(T_arr))
    T_max = T_arr[idx]
    return T_max


# ---------------------------------------------------------------------------
# 7.  MASTER ANALYSIS PIPELINE
# ---------------------------------------------------------------------------

def run_analysis(params):
    """
    Orchestrate all calculations in the correct order.

    Parameters
    ----------
    params : dict
        Keys required:
            "D"       float  — outer diameter (m)
            "d"       float  — inner diameter (m)
            "L"       float  — shaft length (m)
            "G"       float  — shear modulus (Pa)
            "torques" list   — [{"position": float, "value": float}, ...]

    Returns
    -------
    results : dict
        All computed engineering values ready for reporting and plotting.
        Keys: J, x_arr, T_arr, T_max, r_arr, tau_arr,
              tau_max, tau_inner, phi_rad, phi_deg
    """
    D       = params["D"]
    d       = params["d"]
    L       = params["L"]
    G       = params["G"]
    torques = params["torques"]

    # Step 1 — Polar Moment of Inertia
    J = compute_polar_moment(D, d)

    # Step 2 — Internal Torque Diagram  T(x)
    x_arr, T_arr = compute_internal_torque(L, torques)

    # Step 3 — Peak Internal Torque
    T_max = find_peak_torque(T_arr)
    if T_max == 0.0:
        print("  WARNING: All internal torques are zero. "
              "Check that torque positions lie within shaft length.")

    # Step 4 — Radial Shear Stress Distribution  τ(r)
    r_arr, tau_arr = compute_shear_stress_distribution(D, d, J, T_max)

    # Step 5 — Maximum Shear Stress  (at outer fibre)
    tau_max = compute_max_shear_stress(D, J, T_max)

    # Step 6 — Shear Stress at Inner Wall
    tau_inner = abs(T_max) * (d / 2.0) / J if T_max != 0.0 else 0.0

    # Step 7 — Angle of Twist
    phi_rad, phi_deg = compute_angle_of_twist(T_max, L, G, J)

    results = {
        "J"        : J,
        "x_arr"    : x_arr,
        "T_arr"    : T_arr,
        "T_max"    : T_max,
        "r_arr"    : r_arr,
        "tau_arr"  : tau_arr,
        "tau_max"  : tau_max,
        "tau_inner": tau_inner,
        "phi_rad"  : phi_rad,
        "phi_deg"  : phi_deg,
    }
    return results