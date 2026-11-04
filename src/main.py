"""KNWU-CFD-flowvis: standaardoutput voor een OpenFOAM-simulatie (fase 1).

Leest een OpenFOAM-case, berekent frontaal oppervlak en luchtweerstand
(CdA, Cd) en maakt een slice-afbeelding van de stroming rond de geometrie.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from foam_reader import (
    latest_time_dir,
    read_boundary,
    read_dictionary_scalar,
    read_faces,
    read_internal_field,
    read_label_list,
    read_patch_values,
    read_points,
)
from logsetup import TimedReader, setup_logging
from metrics import (
    coefficients,
    collect_wall_field,
    drag_and_frontal_area,
    face_area_vectors,
    face_ids_for_patches,
    projected_silhouette_area,
)
from paths import PathBlockedError, check_path
from visualization import cell_centers, face_centroids, make_slice_figure

HEADER = """FoamFile
{{
    version 2.0;
    format  {fmt};
    class   {cls};
    object  {obj};
}}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
"""


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default=None,
                        help="pad naar de OpenFOAM-case; zonder dit argument vraagt het script om het pad")
    parser.add_argument("--output", default=None, help="uitvoermap (standaard: output-custom binnen de case)")
    parser.add_argument("--patches", default="pilot,stoker", help="komma-gescheiden geometriepatches")
    parser.add_argument("--uinf", type=float, default=None, help="aanloopsnelheid [m/s]; standaard uit system/Variables")
    parser.add_argument("--rho", type=float, default=1.225, help="luchtdichtheid [kg/m3] (standaard 1.225)")
    parser.add_argument("--slice-axis", default="y", choices=["x", "y", "z"], help="as loodrecht op het slice-vlak")
    parser.add_argument("--slice-pos", type=float, default=0.0, help="positie van het slice-vlak langs die as")
    parser.add_argument("--slice-tol", type=float, default=0.01, help="halve slice-dikte [m]")
    parser.add_argument("--area-res", type=float, default=0.002, help="rasterresolutie frontaal oppervlak [m]")
    return parser.parse_args(argv)


def ask_case():
    """Vraag interactief om de map van de OpenFOAM-case tot een geldig pad."""
    while True:
        raw = input("Pad naar de OpenFOAM-case (map met constant/, system/ en tijdmap): ")
        case = Path(raw.strip().strip('"').strip("'"))
        if (case / "constant" / "polyMesh").is_dir():
            return case
        print(f"  Onbekend pad of geen polyMesh gevonden in: {case}")


def main(argv=None):
    args = parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent
    logger = setup_logging(repo_root / "logs")
    reader = TimedReader(logger)
    started = time.perf_counter()

    case = check_path(args.case) if args.case else check_path(ask_case())
    if not (case / "constant" / "polyMesh").is_dir():
        raise SystemExit(f"geen polyMesh gevonden in {case}")
    logger.info("[main] start flowvis voor case %s", case)
    out_dir = Path(args.output) if args.output else case / "output-custom"
    out_dir.mkdir(parents=True, exist_ok=True)
    case_name = case.name

    u_inf = args.uinf
    if u_inf is None:
        u_inf = reader.read(
            "system/Variables", read_dictionary_scalar, case / "system" / "Variables", "u_inlet"
        )

    time_dir = reader.read("tijdmap", latest_time_dir, case)
    poly = case / "constant" / "polyMesh"
    patches = reader.read("boundary", read_boundary, poly / "boundary")
    wanted = [p.strip() for p in args.patches.split(",") if p.strip()]
    gcm = [p for p in patches if p.name in wanted]
    missing = set(wanted) - {p.name for p in gcm}
    if missing:
        raise SystemExit(
            f"patches {sorted(missing)} niet gevonden; beschikbaar: {[p.name for p in patches]}"
        )

    points = reader.read("points", read_points, poly / "points")
    offsets, labels = reader.read("faces", read_faces, poly / "faces")
    owner = reader.read("owner", read_label_list, poly / "owner")
    neighbour = reader.read("neighbour", read_label_list, poly / "neighbour")
    n_cells = int(owner.max()) + 1
    logger.info("[mesh] %d punten, %d vlakken, %d cellen", len(points), len(offsets) - 1, n_cells)

    face_ids = face_ids_for_patches(patches, wanted)
    area_vec = face_area_vectors(points, offsets, labels, face_ids)

    p_file = time_dir / "p"
    p_wall = reader.read(
        "p wandwaarden",
        collect_wall_field, p_file, gcm, owner, read_patch_values, read_internal_field,
    )
    if p_wall is None:
        raise SystemExit(f"geen drukveld gevonden in {time_dir}")

    tau_wall = reader.read(
        "wallShearStress wandwaarden",
        collect_wall_field, time_dir / "wallShearStress", gcm, owner,
        read_patch_values, read_internal_field,
    )
    if tau_wall is None:
        logger.warning("[drag] geen wallShearStress; viskeuze bijdrage is nul")
        tau_wall = np.zeros((len(face_ids), 3))

    f_pressure, f_viscous, _ = drag_and_frontal_area(area_vec, p_wall, tau_wall, args.rho)
    frontal_area = reader.read(
        "frontaal oppervlak",
        projected_silhouette_area, points, offsets, labels, face_ids, args.area_res,
    )
    drag = f_pressure[0] + f_viscous[0]
    cda, cd = coefficients(drag, frontal_area, args.rho, u_inf)
    logger.info(
        "[drag] F_p=%.3f N, F_v=%.3f N, D=%.3f N, A_front=%.4f m2, CdA=%.4f m2",
        f_pressure[0], f_viscous[0], drag, frontal_area, cda,
    )

    u_field, u_uniform = reader.read("U internal", read_internal_field, time_dir / "U")
    if u_uniform:
        u_field = np.tile(u_field[:3], (n_cells, 1))
    u_mag = np.linalg.norm(u_field, axis=1)

    centroids = reader.read("vlakzwaartepunten", face_centroids, points, offsets, labels)
    centers = reader.read("celzwaartepunten", cell_centers, centroids, owner, neighbour, n_cells)
    body_centroids = centroids[face_ids]
    slice_png = out_dir / f"{case_name}_slice_{args.slice_axis}{args.slice_pos:g}.png"
    reader.read(
        "slice",
        make_slice_figure,
        centers,
        u_mag,
        body_centroids,
        args.slice_axis,
        args.slice_pos,
        args.slice_tol,
        u_inf,
        slice_png,
        f"{case_name} - |U| in {args.slice_axis}={args.slice_pos:g} (t={time_dir.name})",
    )

    csv_path = out_dir / "results.csv"
    new_file = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(
                ["case", "time", "u_inf_mps", "rho_kgm3", "frontal_area_m2",
                 "F_pressure_N", "F_viscous_N", "drag_N", "CdA_m2", "Cd", "slice_png"]
            )
        writer.writerow(
            [case_name, time_dir.name, u_inf, args.rho, f"{frontal_area:.6f}",
             f"{f_pressure[0]:.6f}", f"{f_viscous[0]:.6f}", f"{drag:.6f}",
             f"{cda:.6f}", f"{cd:.6f}", slice_png.name]
        )

    logger.info("[main] afgerond in %.1f s", time.perf_counter() - started)
    print(f"\nResultaat voor {case_name} (t={time_dir.name}):")
    print(f"  Frontaal oppervlak : {frontal_area:.4f} m2")
    print(f"  Luchtweerstand     : {drag:.3f} N (druk {f_pressure[0]:.3f} N, viskeus {f_viscous[0]:.3f} N)")
    print(f"  CdA                : {cda:.4f} m2")
    print(f"  Cd                 : {cd:.4f}")
    print(f"  Slice-afbeelding   : {slice_png}")
    print(f"  Tabel              : {csv_path}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except PathBlockedError as exc:
        print(f"GEEN TOEGANG: {exc}", file=sys.stderr)
        sys.exit(2)
