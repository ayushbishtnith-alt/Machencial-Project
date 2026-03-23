/* =============================================================================
   script.js
   -----------------------------------------------------------------------------
   All interactivity for the Torsional Shear Stress Analyser reference card.

   Responsibilities:
     1.  MATERIALS data array             — single source of truth
     2.  buildMaterialList()              — inject mat-row elements into DOM
     3.  buildMaterialTable()             — inject reference table rows
     4.  inferno(t)                       — colour map function (0→1 → RGB)
     5.  drawCrossSection(D, d, T, J)     — canvas heatmap renderer
     6.  recalc()                         — read sliders, run maths, update UI
     7.  Event listeners                  — wired at bottom of file
   ============================================================================= */


/* ─────────────────────────────────────────────────────────────────────────── */
/* 1.  MATERIALS DATA                                                          */
/* ─────────────────────────────────────────────────────────────────────────── */

/*
 * Each material object holds:
 *   sym  — chemical symbol shown in badge
 *   name — display name
 *   G    — shear modulus in GPa
 *   app  — typical engineering application (for the reference table)
 */
const MATERIALS = [
  { sym: "Fe", name: "Structural Steel",        G: 80, app: "Shafts, axles, structural frames"   },
  { sym: "Al", name: "Aluminium Alloy 6061",    G: 26, app: "Aerospace, lightweight drive systems" },
  { sym: "Cu", name: "Copper",                  G: 45, app: "Electrical machinery, conductors"    },
  { sym: "Ti", name: "Titanium Ti-6Al4V",       G: 43, app: "Medical implants, aerospace"         },
  { sym: "SS", name: "Stainless Steel 304",     G: 77, app: "Food, marine, chemical plant"        },
  { sym: "CI", name: "Cast Iron",               G: 40, app: "Machine bases, pump housings"        },
];

/* Currently selected material index */
let selectedMat = 0;


/* ─────────────────────────────────────────────────────────────────────────── */
/* 2.  BUILD MATERIAL SELECTOR LIST                                            */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Dynamically generate the clickable material rows inside #mat-list.
 * Each row stores its index as a data attribute so click handlers can
 * read it without closures over the loop variable.
 */
function buildMaterialList() {
  const container = document.getElementById("mat-list");
  container.innerHTML = ""; // clear any existing rows

  MATERIALS.forEach(function (mat, index) {
    const row     = document.createElement("div");
    row.className = "mat-row" + (index === 0 ? " active" : "");
    row.dataset.index = index;

    row.innerHTML =
      '<span class="mat-sym">'  + mat.sym  + '</span>'  +
      '<span class="mat-name">' + mat.name + '</span>'  +
      '<span class="mat-g">'    + mat.G    + ' GPa</span>';

    row.addEventListener("click", function () {
      selectedMat = parseInt(this.dataset.index);

      // Remove .active from all rows, then add to clicked row
      document.querySelectorAll(".mat-row").forEach(function (r) {
        r.classList.remove("active");
      });
      this.classList.add("active");

      recalc(); // recalculate with new G value
    });

    container.appendChild(row);
  });
}


/* ─────────────────────────────────────────────────────────────────────────── */
/* 3.  BUILD MATERIAL REFERENCE TABLE                                          */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Populate the <tbody> of .mat-table with one row per material.
 * Keeps the table in sync with the MATERIALS array automatically.
 */
function buildMaterialTable() {
  const tbody = document.querySelector(".mat-table tbody");
  if (!tbody) return;

  MATERIALS.forEach(function (mat, index) {
    const tr = document.createElement("tr");
    tr.innerHTML =
      "<td>" + (index + 1) + "</td>"  +
      "<td>" + mat.name + "</td>"     +
      '<td><span class="sym-badge">' + mat.sym + "</span></td>" +
      '<td class="g-value">' + mat.G + "</td>"  +
      '<td class="app-note">' + mat.app + "</td>";
    tbody.appendChild(tr);
  });
}


/* ─────────────────────────────────────────────────────────────────────────── */
/* 4.  INFERNO COLOUR MAP                                                      */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Map a normalised value t ∈ [0, 1] to an RGB triplet using an
 * approximation of matplotlib's "inferno" colourmap.
 *
 * Colour stops (t, [R, G, B]):
 *   0.00 → very dark purple/black
 *   0.13 → deep purple
 *   ...
 *   1.00 → pale yellow (maximum stress)
 *
 * @param  {number} t  — normalised position in [0, 1]
 * @returns {number[]} — [R, G, B] each in [0, 255]
 */
function inferno(t) {
  var stops = [
    [0.00, [  0,   0,   4]],
    [0.13, [ 31,  12,  72]],
    [0.26, [ 85,  15, 109]],
    [0.40, [139,  41, 129]],
    [0.55, [188,  80, 144]],
    [0.70, [229, 134, 138]],
    [0.82, [246, 178,  97]],
    [0.92, [251, 223,  75]],
    [1.00, [252, 255, 164]],
  ];

  for (var i = 0; i < stops.length - 1; i++) {
    var t0 = stops[i][0],     c0 = stops[i][1];
    var t1 = stops[i + 1][0], c1 = stops[i + 1][1];

    if (t >= t0 && t <= t1) {
      var f = (t - t0) / (t1 - t0); // interpolation factor in this segment
      return [
        Math.round(c0[0] + f * (c1[0] - c0[0])),
        Math.round(c0[1] + f * (c1[1] - c0[1])),
        Math.round(c0[2] + f * (c1[2] - c0[2])),
      ];
    }
  }

  return [252, 255, 164]; // fallback: maximum colour
}


/* ─────────────────────────────────────────────────────────────────────────── */
/* 5.  CANVAS CROSS-SECTION HEATMAP                                           */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Render a pixel-level stress heatmap onto the <canvas id="xsec"> element.
 *
 * Algorithm:
 *   For every pixel (px, py) in the canvas:
 *     1. Convert pixel coordinates to shaft coordinates (y_m, z_m) in metres
 *     2. Compute radius r = sqrt(y_m² + z_m²)
 *     3. If r > R_outer  → transparent (outside shaft)
 *        If r < R_inner  → very dark  (hollow core, τ = 0)
 *        Otherwise       → inferno(r / R_outer) colour (τ = Tr/J)
 *
 * Then draws outer and inner circle outlines on top.
 *
 * @param {number} D  — outer diameter (metres)
 * @param {number} d  — inner diameter (metres)
 * @param {number} T  — applied torque (N·m)
 * @param {number} J  — polar moment of inertia (m⁴)
 */
function drawCrossSection(D, d, T, J) {
  var canvas  = document.getElementById("xsec");
  var ctx     = canvas.getContext("2d");
  var W       = canvas.width;
  var H       = canvas.height;

  var cx      = W / 2;
  var cy      = H / 2;
  var scale   = (W * 0.44) / (D / 2);  // pixels per metre

  var R_outer = D / 2;
  var R_inner = d / 2;

  ctx.clearRect(0, 0, W, H);

  /* --- Pixel-by-pixel stress colouring --- */
  var imgData = ctx.createImageData(W, H);

  for (var py = 0; py < H; py++) {
    for (var px = 0; px < W; px++) {

      // Convert pixel position to shaft cross-section coordinates (metres)
      var y_m = (px - cx) / scale;
      var z_m = (py - cy) / scale;
      var r   = Math.sqrt(y_m * y_m + z_m * z_m);

      var idx = (py * W + px) * 4;  // index into flat RGBA array

      if (r > R_outer) {
        /* Outside shaft — fully transparent so page background shows */
        imgData.data[idx]     = 0;
        imgData.data[idx + 1] = 0;
        imgData.data[idx + 2] = 0;
        imgData.data[idx + 3] = 0;

      } else if (r < R_inner) {
        /* Hollow core — dark fill, no stress */
        imgData.data[idx]     = 18;
        imgData.data[idx + 1] = 22;
        imgData.data[idx + 2] = 36;
        imgData.data[idx + 3] = 255;

      } else {
        /* Material wall — stress varies linearly with r */
        var t     = r / R_outer;          // normalised radius: 0 at inner, 1 at outer
        var rgb   = inferno(t);
        imgData.data[idx]     = rgb[0];
        imgData.data[idx + 1] = rgb[1];
        imgData.data[idx + 2] = rgb[2];
        imgData.data[idx + 3] = 255;
      }
    }
  }

  ctx.putImageData(imgData, 0, 0);

  /* --- Outer boundary circle --- */
  ctx.strokeStyle = "rgba(200, 215, 255, 0.65)";
  ctx.lineWidth   = 1.5;
  ctx.beginPath();
  ctx.arc(cx, cy, R_outer * scale, 0, Math.PI * 2);
  ctx.stroke();

  /* --- Inner boundary circle (dashed) --- */
  ctx.strokeStyle = "rgba(160, 175, 220, 0.35)";
  ctx.lineWidth   = 1.0;
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.arc(cx, cy, R_inner * scale, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]); // reset dash
}


/* ─────────────────────────────────────────────────────────────────────────── */
/* 6.  MAIN CALCULATION & UI UPDATE FUNCTION                                   */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Read all slider values, run torsion calculations, and update the UI.
 *
 * Called on every slider input event and on material row click.
 *
 * Calculations (matching Python calculations.py exactly):
 *   J        = π/32 · (D⁴ − d⁴)
 *   τ_max    = T · (D/2) / J
 *   τ_inner  = T · (d/2) / J
 *   φ        = T · L / (G · J)
 */
function recalc() {

  /* --- Read slider values --- */
  var D_mm  = parseFloat(document.getElementById("sD").value);  // mm
  var d_mm  = parseFloat(document.getElementById("sd").value);  // mm
  var L_mm  = parseFloat(document.getElementById("sL").value);  // mm
  var T_Nm  = parseFloat(document.getElementById("sT").value);  // N·m

  /* --- Display slider values in labels --- */
  document.getElementById("vD").textContent = D_mm + " mm";
  document.getElementById("vd").textContent = d_mm + " mm";
  document.getElementById("vL").textContent = L_mm + " mm";
  document.getElementById("vT").textContent = T_Nm + " N·m";

  /* --- Validate: inner must be less than outer --- */
  var warn = document.getElementById("geom-warn");
  if (d_mm >= D_mm) {
    warn.classList.add("visible");
    d_mm = D_mm - 2;   // clamp to prevent division issues
  } else {
    warn.classList.remove("visible");
  }

  /* --- Convert to SI units (metres, Pa) --- */
  var D  = D_mm * 1e-3;                        // m
  var d  = d_mm * 1e-3;                        // m
  var L  = L_mm * 1e-3;                        // m
  var G  = MATERIALS[selectedMat].G * 1e9;     // Pa

  /* --- Engineering calculations --- */

  // J = π/32 · (D⁴ − d⁴)
  var J = (Math.PI / 32.0) * (Math.pow(D, 4) - Math.pow(d, 4));

  // τ_max = T · (D/2) / J     (at outer fibre r = D/2)
  var tau_max = T_Nm * (D / 2.0) / J;

  // τ_inner = T · (d/2) / J   (at inner wall r = d/2)
  var tau_inner = T_Nm * (d / 2.0) / J;

  // φ = T · L / (G · J)
  var phi_rad = (T_Nm * L) / (G * J);
  var phi_deg = phi_rad * (180.0 / Math.PI);

  /* --- Update metric cards --- */

  document.getElementById("mJ").innerHTML =
    (J * 1e12).toFixed(1) + "<small>mm⁴</small>";

  document.getElementById("mTau").innerHTML =
    (tau_max / 1e6).toFixed(2) + "<small>MPa</small>";

  document.getElementById("mTauI").innerHTML =
    (tau_inner / 1e6).toFixed(2) + "<small>MPa</small>";

  document.getElementById("mPhi").innerHTML =
    phi_deg.toFixed(3) + "<small>°</small>";

  /* --- Stress utilisation bar ---
   *
   * Steel shear yield strength ≈ σ_y / √3 (von Mises) ≈ 580 / 1.732 ≈ 335 MPa.
   * Using 290 MPa as conservative reference for the utilisation bar display.
   */
  var yieldShear  = 290;   // MPa (reference)
  var utilPct     = Math.min((tau_max / 1e6) / yieldShear * 100, 100);

  document.getElementById("util-pct").textContent = utilPct.toFixed(0) + "%";

  var bar = document.getElementById("util-bar");
  bar.style.width = utilPct.toFixed(1) + "%";

  // Remove all state classes then apply the appropriate one
  bar.classList.remove("safe", "warn", "danger");
  if (utilPct < 40) {
    bar.classList.add("safe");
  } else if (utilPct < 75) {
    bar.classList.add("warn");
  } else {
    bar.classList.add("danger");
  }

  /* --- Redraw cross-section heatmap --- */
  drawCrossSection(D, d, T_Nm, J);
}


/* ─────────────────────────────────────────────────────────────────────────── */
/* 7.  INITIALISATION & EVENT LISTENERS                                        */
/* ─────────────────────────────────────────────────────────────────────────── */

/**
 * Wire all slider input events to recalc().
 * Called once on DOMContentLoaded.
 */
function initEventListeners() {
  var sliderIds = ["sD", "sd", "sL", "sT"];

  sliderIds.forEach(function (id) {
    var slider = document.getElementById(id);
    if (slider) {
      slider.addEventListener("input", recalc);
    }
  });
}

/**
 * Entry point — runs after the DOM is fully parsed.
 *
 * Order matters:
 *   1. Build material selector (needs DOM element #mat-list)
 *   2. Build reference table   (needs DOM element .mat-table tbody)
 *   3. Wire event listeners    (needs slider elements)
 *   4. Initial calculation     (populates results and draws canvas)
 */
document.addEventListener("DOMContentLoaded", function () {
  buildMaterialList();
  buildMaterialTable();
  initEventListeners();
  recalc();   // populate all values on first load
});