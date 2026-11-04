"""Unittests voor KNWU-CFD-flowvis (fictieve minicase, geen echte data)."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from foam_reader import (
    read_boundary,
    read_dictionary_scalar,
    read_faces,
    read_internal_field,
    read_label_list,
    read_patch_values,
    read_points,
)
from metrics import (
    collect_wall_field,
    coefficients,
    drag_and_frontal_area,
    face_area_vectors,
    face_ids_for_patches,
    projected_silhouette_area,
)
from paths import PathBlockedError, check_path
from visualization import cell_centers, face_centroids, make_slice_figure

FOAM_HEADER = (
    "FoamFile\n{{\n    version 2.0;\n    format  {fmt};\n    class   {cls};\n"
    "    object  {obj};\n}}\n// * * * * * * * * * * * * * * * * * * * * * * //\n\n"
)

POINTS = [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)]
# body = xMin-vlak (1 2 3 0): normaal wijst het domein uit (-x).
FACES = [[1, 2, 3, 0], [7, 6, 5, 4], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="ascii")


def write_mini_case(root, body_bc="fixedValue"):
    """Schrijf een fictieve case: een eenheidscel in een doos van 1 m3."""
    poly = root / "constant" / "polyMesh"
    write(poly / "points", FOAM_HEADER.format(fmt="ascii", cls="vectorField", obj="points")
          + f"{len(POINTS)}\n(\n" + "".join(f"({x:g} {y:g} {z:g})\n" for x, y, z in POINTS) + ")\n")
    write(poly / "faces", FOAM_HEADER.format(fmt="ascii", cls="faceList", obj="faces")
          + f"{len(FACES)}\n(\n"
          + "".join(f"{len(f)}(" + " ".join(map(str, f)) + ")\n" for f in FACES)
          + ")\n")
    write(poly / "owner", FOAM_HEADER.format(fmt="ascii", cls="labelList", obj="owner")
          + f"{len(FACES)}\n(\n" + "0\n" * len(FACES) + ")\n")
    write(poly / "neighbour", FOAM_HEADER.format(fmt="ascii", cls="labelList", obj="neighbour")
          + "0\n(\n)\n")
    write(poly / "boundary", FOAM_HEADER.format(fmt="ascii", cls="polyBoundaryMesh", obj="boundary")
          + "2\n(\n    body\n    {\n        type wall;\n        nFaces 1;\n        startFace 0;\n    }\n"
          + "    farfield\n    {\n        type patch;\n        nFaces 5;\n        startFace 1;\n    }\n)\n")

    t0 = root / "0"
    if body_bc == "fixedValue":
        body_p = "        type            fixedValue;\n        value           uniform 2;"
    else:
        body_p = "        type            zeroGradient;"
    write(t0 / "p", FOAM_HEADER.format(fmt="ascii", cls="volScalarField", obj="p")
          + "dimensions [0 2 -2 0 0 0 0];\n\ninternalField   nonuniform List<scalar> 1(0);\n\n"
          + "boundaryField\n{\n    body\n    {\n" + body_p + ";\n    }\n"
          + "    farfield\n    {\n        type            fixedValue;\n        value           uniform 0;\n    }\n}\n")
    write(t0 / "U", FOAM_HEADER.format(fmt="ascii", cls="volVectorField", obj="U")
          + "dimensions [0 1 -1 0 0 0 0];\n\ninternalField   nonuniform List<vector> 1((1 0 0));\n\n"
          + "boundaryField\n{\n    body\n    {\n        type            noSlip;\n        value           uniform (0 0 0);\n    }\n"
          + "    farfield\n    {\n        type            fixedValue;\n        value           uniform (1 0 0);\n    }\n}\n")
    write(t0 / "wallShearStress", FOAM_HEADER.format(fmt="ascii", cls="volVectorField", obj="wallShearStress")
          + "internalField   uniform (0 0 0);\n\n"
          + "boundaryField\n{\n    body\n    {\n        type            calculated;\n"
          + "        value           nonuniform List<vector> 1((0.5 0 0));\n    }\n"
          + "    farfield\n    {\n        type            calculated;\n        value           uniform (0 0 0);\n    }\n}\n")
    write(root / "system" / "Variables", "u_inlet  1.0;\nsolver simpleFoam;\n")
    return root


def read_mini_mesh(case):
    poly = case / "constant" / "polyMesh"
    points = read_points(poly / "points")
    offsets, labels = read_faces(poly / "faces")
    owner = read_label_list(poly / "owner")
    neighbour = read_label_list(poly / "neighbour")
    patches = read_boundary(poly / "boundary")
    return points, offsets, labels, owner, neighbour, patches


class MiniCaseTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.case = write_mini_case(Path(self.tmp.name) / "mini")

    def tearDown(self):
        self.tmp.cleanup()

    def test_frontal_area_and_drag(self):
        points, offsets, labels, owner, neighbour, patches = read_mini_mesh(self.case)
        face_ids = face_ids_for_patches(patches, ["body"])
        area_vec = face_area_vectors(points, offsets, labels, face_ids)
        np.testing.assert_allclose(area_vec[0], (-1, 0, 0), atol=1e-12)

        p_file = self.case / "0" / "p"
        p_wall = collect_wall_field(p_file, [patches[0]], owner, read_patch_values, read_internal_field)
        tau_wall = collect_wall_field(self.case / "0" / "wallShearStress", [patches[0]], owner,
                                      read_patch_values, read_internal_field)
        f_pressure, f_viscous, _ = drag_and_frontal_area(area_vec, p_wall, tau_wall, rho=1.0)
        self.assertAlmostEqual(f_pressure[0], -2.0)
        self.assertAlmostEqual(f_viscous[0], -0.5)
        silhouette = projected_silhouette_area(points, offsets, labels, face_ids, res=0.01)
        self.assertAlmostEqual(silhouette, 1.0, delta=0.01)
        cda, cd = coefficients(abs(f_pressure[0] + f_viscous[0]), silhouette, rho=1.0, u_inf=1.0)
        self.assertAlmostEqual(cda, 5.0, delta=0.05)
        self.assertAlmostEqual(cd, 5.0, delta=0.05)

    def test_zero_gradient_pressure_fallback(self):
        case = write_mini_case(Path(self.tmp.name) / "mini_zg", body_bc="zeroGradient")
        points, offsets, labels, owner, neighbour, patches = read_mini_mesh(case)
        face_ids = face_ids_for_patches(patches, ["body"])
        area_vec = face_area_vectors(points, offsets, labels, face_ids)
        p_wall = collect_wall_field(case / "0" / "p", [patches[0]], owner,
                                    read_patch_values, read_internal_field)
        np.testing.assert_allclose(p_wall, [0.0])
        f_pressure, f_viscous, _ = drag_and_frontal_area(area_vec, p_wall, np.zeros((1, 3)), rho=1.0)
        self.assertAlmostEqual(f_pressure[0], 0.0)

    def test_cell_centers_and_slice(self):
        points, offsets, labels, owner, neighbour, patches = read_mini_mesh(self.case)
        cents = face_centroids(points, offsets, labels)
        centers = cell_centers(cents, owner, neighbour, n_cells=1)
        np.testing.assert_allclose(centers[0], (0.5, 0.5, 0.5), atol=1e-6)
        u_mag = np.array([1.0])
        out = Path(self.tmp.name) / "slice.png"
        make_slice_figure(centers, u_mag, cents[face_ids_for_patches(patches, ["body"])],
                          "y", 0.5, 0.25, 1.0, out, "test")
        self.assertTrue(out.exists() and out.stat().st_size > 0)

    def test_binary_compact_faces_roundtrip(self):
        """De binaire faceCompactList zoals in de echte example-case."""
        target = Path(self.tmp.name) / "faces_bin"
        offsets = np.array([0, 4, 8, 12, 16, 20, 24], dtype="<i4")
        labels = np.array([v for f in FACES for v in f], dtype="<i4")
        header = FOAM_HEADER.format(fmt="binary", cls="faceCompactList", obj="faces").encode()
        blob = (header + f"{len(offsets)}\n(\n".encode() + offsets.tobytes()
                + b"\n)\n\n" + f"{len(labels)}\n(\n".encode() + labels.tobytes() + b"\n)\n")
        target.write_bytes(blob)
        got_offsets, got_labels = read_faces(target)
        np.testing.assert_array_equal(got_offsets, offsets.astype(np.int64))
        np.testing.assert_array_equal(got_labels, labels)

    def test_uniform_internal_field(self):
        vals, uniform = read_internal_field(self.case / "0" / "wallShearStress")
        self.assertTrue(uniform)
        np.testing.assert_allclose(vals, [0, 0, 0])

    def test_dictionary_scalar(self):
        self.assertAlmostEqual(read_dictionary_scalar(self.case / "system" / "Variables", "u_inlet"), 1.0)


class PathBlockTestCase(unittest.TestCase):
    def test_blocks_forbidden_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in [".env", "data/private/case.foam", "logs/runtime/x.log", "a/logs/test/b"]:
                with self.assertRaises(PathBlockedError):
                    check_path(Path(tmp) / bad)
            ok = Path(tmp) / " Run_Tandem_000"
            self.assertEqual(check_path(ok), ok.resolve())


if __name__ == "__main__":
    unittest.main()
