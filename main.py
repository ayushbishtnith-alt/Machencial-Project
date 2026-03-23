# =============================================================================
# main.py
# -----------------------------------------------------------------------------
# Entry point for the Torsional Shear Stress Analyser.
#
# Run with:
#   python main.py
#
# Dependencies (standard scientific Python stack):
#   pip install numpy matplotlib
#
# Project file structure:
#   main.py           ← this file  (entry point)
#   inputs.py         ← user input + material library
#   calculations.py   ← all engineering maths
#   plotting.py       ← all matplotlib graphs
#   outputs.py        ← terminal summary + text export
# =============================================================================

from inputs       import get_shaft_inputs
from calculations import run_analysis
from plotting     import generate_all_plots
from outputs      import print_summary, export_to_txt


def main():
    """
    Master controller: runs the full analysis pipeline.

    Pipeline
    --------
    1. Collect user inputs          (inputs.py)
    2. Run all engineering calcs    (calculations.py)
    3. Print formatted summary      (outputs.py)
    4. Generate 4-panel plot figure (plotting.py)
    5. Optionally export to .txt    (outputs.py)
    """
    print("\n" + "█" * 62)
    print("█  TORSIONAL SHEAR STRESS ANALYSER — HOLLOW SHAFT        █")
    print("█" * 62)
    print("  Classical Torsion Theory  │  τ = Tr/J  │  J = π/32(D⁴−d⁴)")
    print("─" * 62)

    try:
        # ── Step 1:  Gather all inputs ─────────────────────────────────
        params = get_shaft_inputs()

        # ── Step 2:  Run engineering calculations ──────────────────────
        print("\n  ⟳  Running calculations ...")
        results = run_analysis(params)

        # ── Step 3:  Print results to terminal ─────────────────────────
        print_summary(params, results)

        # ── Step 4:  Generate and display matplotlib plots ─────────────
        print("  ⟳  Generating plots ...")
        generate_all_plots(params, results)

        # ── Step 5:  Optional text export ──────────────────────────────
        save = input("  Export results to text file? [y/n]: ").strip().lower()
        if save == "y":
            export_to_txt(params, results)

        print("\n  ✔  Analysis complete.\n")

    except ValueError as e:
        print(f"\n  ✖  Input Error: {e}")
    except KeyboardInterrupt:
        print("\n\n  ✖  Analysis cancelled by user (Ctrl+C).")


if __name__ == "__main__":
    main()