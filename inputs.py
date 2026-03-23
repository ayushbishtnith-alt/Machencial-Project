# =============================================================================
# inputs.py
# -----------------------------------------------------------------------------
# All user input handling for the torsional shear stress analyser.
# Responsibilities:
#   - Safe numeric input with validation
#   - Material selection from built-in library
#   - Torque load collection (position + magnitude)
#   - Master input function that returns all shaft parameters
# =============================================================================


# ---------------------------------------------------------------------------
# MATERIAL LIBRARY
# ---------------------------------------------------------------------------

MATERIALS = {
    "1": {"name": "Structural Steel",        "G_GPa": 80.0,  "symbol": "Fe"},
    "2": {"name": "Aluminium Alloy 6061",    "G_GPa": 26.0,  "symbol": "Al"},
    "3": {"name": "Copper",                  "G_GPa": 45.0,  "symbol": "Cu"},
    "4": {"name": "Titanium Alloy Ti-6Al4V", "G_GPa": 43.0,  "symbol": "Ti"},
    "5": {"name": "Stainless Steel 304",     "G_GPa": 77.0,  "symbol": "SS"},
    "6": {"name": "Cast Iron",               "G_GPa": 40.0,  "symbol": "CI"},
    "7": {"name": "Custom / Manual Entry",   "G_GPa": None,  "symbol": "??"},
}


# ---------------------------------------------------------------------------
# SAFE FLOAT INPUT
# ---------------------------------------------------------------------------

def get_float(prompt, min_val=None, max_val=None):
    """
    Prompt the user for a floating-point number and validate the range.

    Loops until:
      - The input can be converted to float  (handles typos like "abc")
      - The value is strictly greater than min_val  (if provided)
      - The value is ≤ max_val                       (if provided)

    Parameters
    ----------
    prompt  : str   — text shown to the user
    min_val : float — exclusive lower bound (value must be > min_val)
    max_val : float — inclusive upper bound (value must be ≤ max_val)

    Returns
    -------
    value : float — validated user input
    """
    while True:
        try:
            value = float(input(prompt))
            if min_val is not None and value <= min_val:
                print(f"  ✖  Value must be greater than {min_val}. Try again.")
                continue
            if max_val is not None and value > max_val:
                print(f"  ✖  Value must be ≤ {max_val}. Try again.")
                continue
            return value
        except ValueError:
            print("  ✖  Invalid input. Please enter a numeric value.")


# ---------------------------------------------------------------------------
# MATERIAL SELECTION
# ---------------------------------------------------------------------------

def select_material():
    """
    Display the material menu and return the chosen material's properties.

    Shows a formatted table of available materials with their shear moduli.
    If the user selects option 7 (Custom), prompts for manual G entry.

    Returns
    -------
    material_name : str   — human-readable material name
    G             : float — shear modulus in Pa (converted from GPa)
    """
    print("\n  ┌─────────────────────────────────────────────────┐")
    print("  │              MATERIAL SELECTION                 │")
    print("  ├────┬──────────────────────────────┬─────────────┤")
    for key, mat in MATERIALS.items():
        g_str = f"{mat['G_GPa']} GPa" if mat["G_GPa"] else "User-defined"
        print(f"  │ {key}  │  {mat['name']:<28} │ {g_str:>10}  │")
    print("  └────┴──────────────────────────────┴─────────────┘")

    choice = input("  Select material [1–7]: ").strip()
    if choice not in MATERIALS:
        print("  ✖  Invalid choice. Defaulting to Structural Steel.")
        choice = "1"

    mat = MATERIALS[choice]

    if mat["G_GPa"] is None:
        G_GPa = get_float("  Enter Shear Modulus G (GPa): ", min_val=0)
    else:
        G_GPa = mat["G_GPa"]

    print(f"  ✔  Material: {mat['name']}  |  G = {G_GPa} GPa")

    # Convert GPa → Pa for all downstream calculations
    return mat["name"], G_GPa * 1e9


# ---------------------------------------------------------------------------
# TORQUE LOAD COLLECTION
# ---------------------------------------------------------------------------

def get_torque_inputs(shaft_length):
    """
    Collect one or more point torques applied at known positions along the shaft.

    Sign convention:  + = clockwise (CW),  − = counter-clockwise (CCW)

    Parameters
    ----------
    shaft_length : float — shaft length in metres (used to validate positions)

    Returns
    -------
    torques : list of dict
        Each dict: {"position": float (m), "value": float (N·m)}
        List is sorted by position (ascending) for correct equilibrium.
    """
    print("\n  ┌──────────────────────────────────────────────────────┐")
    print("  │               TORQUE LOAD INPUTS                    │")
    print("  │  Enter each applied torque and its axial position.  │")
    print("  │  Sign convention:  + = CW,   − = CCW                │")
    print("  └──────────────────────────────────────────────────────┘")

    n = int(get_float("  How many torque loads? (1–10): ", min_val=0, max_val=10))

    torques = []
    for i in range(n):
        print(f"\n  --- Torque Load #{i + 1} ---")
        pos = get_float(
            f"  Position along shaft  (0 to {shaft_length * 1e3:.0f} mm): ",
            min_val=-0.0001,
            max_val=shaft_length
        )
        val = get_float("  Torque magnitude (N·m, can be negative): ")
        torques.append({"position": pos, "value": val})

    # Sort by axial position so the method-of-sections loop works correctly
    torques.sort(key=lambda t: t["position"])
    return torques


# ---------------------------------------------------------------------------
# MASTER INPUT FUNCTION
# ---------------------------------------------------------------------------

def get_shaft_inputs():
    """
    Collect all shaft parameters from the user in a structured session.

    Sequence
    --------
    1. Outer and inner diameters (mm → converted to m)
    2. Shaft length              (mm → converted to m)
    3. Material selection        (returns G in Pa)
    4. Torque loads              (position in mm → m, value in N·m)

    Returns
    -------
    params : dict
        {
          "D"       : float  — outer diameter (m),
          "d"       : float  — inner diameter (m),
          "L"       : float  — shaft length   (m),
          "G"       : float  — shear modulus  (Pa),
          "material": str    — material name,
          "torques" : list   — sorted torque load list
        }

    Raises
    ------
    ValueError  if inner diameter ≥ outer diameter
    """
    print("\n" + "=" * 62)
    print("   TORSIONAL SHEAR STRESS ANALYSER — HOLLOW CIRCULAR SHAFT")
    print("=" * 62)

    print("\n  ── SHAFT GEOMETRY ─────────────────────────────────────")
    outer_d = get_float("  Outer Diameter  D  (mm): ", min_val=0) * 1e-3
    inner_d = get_float("  Inner Diameter  d  (mm): ", min_val=0) * 1e-3

    if inner_d >= outer_d:
        raise ValueError(
            "Inner diameter must be strictly less than outer diameter."
        )

    shaft_length = get_float("  Shaft Length    L  (mm): ", min_val=0) * 1e-3

    print("\n  ── MATERIAL ────────────────────────────────────────────")
    material_name, G = select_material()

    print("\n  ── LOADING ─────────────────────────────────────────────")
    torques = get_torque_inputs(shaft_length)

    params = {
        "D"       : outer_d,
        "d"       : inner_d,
        "L"       : shaft_length,
        "G"       : G,
        "material": material_name,
        "torques" : torques,
    }
    return params