"""Slice-visualisatie van de stroming rond de geometrie."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AXIS_INDEX = {"x": 0, "y": 1, "z": 2}


def face_centroids(points, offsets, labels, block_faces=2_000_000):
    """Zwaartepunt per vlak, in blokken om het geheugengebruik te begrenzen."""
    n_faces = len(offsets) - 1
    cents = np.empty((n_faces, 3), dtype=np.float32)
    f0 = 0
    while f0 < n_faces:
        f1 = min(n_faces, f0 + block_faces)
        v0, v1 = int(offsets[f0]), int(offsets[f1])
        pts = points[labels[v0:v1]].astype(np.float32)
        starts = (offsets[f0:f1] - v0).astype(np.int64)
        sizes = np.diff(offsets[f0 : f1 + 1])
        cents[f0:f1] = np.add.reduceat(pts, starts) / sizes[:, None].astype(np.float32)
        f0 = f1
    return cents


def cell_centers(centroids, owner, neighbour, n_cells):
    """Grof celzwaartepunt: gemiddelde van de zwaartepunten van de celvlakken."""
    n_int = neighbour.size  # interne vlakken staan vooraan
    count = np.bincount(owner, minlength=n_cells) + np.bincount(neighbour, minlength=n_cells)
    count[count == 0] = 1
    centers = np.empty((n_cells, 3))
    for k in range(3):
        centers[:, k] = (
            np.bincount(owner, weights=centroids[:, k], minlength=n_cells)
            + np.bincount(neighbour, weights=centroids[:n_int, k], minlength=n_cells)
        ) / count
    return centers


def _plane_coords(arr, axis):
    if axis == "y":
        return arr[:, 0], arr[:, 2]
    if axis == "z":
        return arr[:, 0], arr[:, 1]
    return arr[:, 1], arr[:, 2]


def _plane_labels(axis):
    if axis == "y":
        return "x [m]", "z [m]"
    if axis == "z":
        return "x [m]", "y [m]"
    return "y [m]", "z [m]"


def make_slice_figure(cell_centers_arr, u_mag, body_centroids, axis, pos, tol, u_inf, out_png, title):
    """Maak een slice-afbeelding van |U| in het vlak loodrecht op `axis`."""
    ai = AXIS_INDEX[axis]
    mask = np.abs(cell_centers_arr[:, ai] - pos) <= tol
    if not mask.any():
        raise ValueError(f"geen cellen in het slice-vlak {axis}={pos} (tolerantie {tol})")
    h, v = _plane_coords(cell_centers_arr[mask], axis)
    xlabel, ylabel = _plane_labels(axis)
    fig, ax = plt.subplots(figsize=(12, 6))
    if mask.sum() >= 3:
        tpc = ax.tripcolor(h, v, u_mag[mask], cmap="viridis", vmin=0, vmax=u_inf * 1.05)
        fig.colorbar(tpc, ax=ax, label="|U| [m/s]")
    else:
        sc = ax.scatter(h, v, c=u_mag[mask], cmap="viridis", vmin=0, vmax=u_inf * 1.05, s=40)
        fig.colorbar(sc, ax=ax, label="|U| [m/s]")
    if body_centroids is not None and len(body_centroids):
        bm = np.abs(body_centroids[:, ai] - pos) <= 2 * tol
        if bm.any():
            bh, bv = _plane_coords(body_centroids[bm], axis)
            ax.plot(bh, bv, "k.", ms=1, alpha=0.5)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    return out_png
