"""Berekeningen: frontaal oppervlak, luchtweerstand en CdA/Cd."""
from pathlib import Path

import numpy as np


def face_ids_for_patches(patches, names):
    ids = []
    for p in patches:
        if p.name in names:
            ids.append(np.arange(p.start_face, p.start_face + p.n_faces, dtype=np.int64))
    if not ids:
        return np.empty(0, dtype=np.int64)
    return np.concatenate(ids)


def face_area_vectors(points, offsets, labels, face_ids):
    """Oppervlaktevectoren (Newell) per gevraagd vlak; normaal wijst uit het domein."""
    starts = offsets[face_ids]
    sizes = np.diff(offsets)[face_ids]
    area = np.zeros((face_ids.size, 3))
    for s in np.unique(sizes):
        sel = np.nonzero(sizes == s)[0]
        idx = starts[sel][:, None] + np.arange(s, dtype=np.int64)[None, :]
        verts = points[labels[idx]]
        cross = np.cross(verts, np.roll(verts, -1, axis=1))
        area[sel] = 0.5 * cross.sum(axis=1)
    return area


def collect_wall_field(field_file, gcm_patches, owner, read_values, read_internal):
    """Lees wandwaarden per patch; geeft (M,) voor scalaire en (M,3) voor vectorvelden.

    Ontbreekt het bestand, dan None. Heeft een patch geen 'value'-invoer
    (bijvoorbeeld zeroGradient), dan wordt de waarde van de aangrenzende cel
    gebruikt.
    """
    if not Path(field_file).exists():
        return None
    parts = []
    internal = None
    for p in gcm_patches:
        n = p.n_faces
        vals = read_values(field_file, p.name)
        if vals is not None:
            arr, uniform = vals
            if uniform:
                arr = np.full(n, float(arr[0])) if arr.size == 1 else np.tile(arr.astype(np.float64), (n, 1))
            parts.append(arr)
        else:
            if internal is None:
                internal, _ = read_internal(field_file)
            seg = internal[owner[p.start_face : p.start_face + n]]
            parts.append(seg)
    return np.concatenate(parts, axis=0)


def projected_silhouette_area(points, offsets, labels, face_ids, res=0.002):
    """Frontaal oppervlak als silhouet: unite van de y-z-projectie van alle vlakken.

    De som van |A_x| meetelt ook rug- en binnenzijdes van ledematen mee; de
    gerasteriseerde projectie geeft daarom de echte voorzetoppervlakte.
    """
    if face_ids.size == 0:
        return 0.0
    starts = offsets[face_ids]
    sizes = np.diff(offsets)[face_ids]
    ymin = np.inf
    ymax = -np.inf
    zmin = np.inf
    zmax = -np.inf
    for s in np.unique(sizes):
        sel = np.nonzero(sizes == s)[0]
        idx = starts[sel][:, None] + np.arange(s, dtype=np.int64)[None, :]
        verts = points[labels[idx]][:, :, 1:3]
        ymin = min(ymin, verts[..., 0].min())
        ymax = max(ymax, verts[..., 0].max())
        zmin = min(zmin, verts[..., 1].min())
        zmax = max(zmax, verts[..., 1].max())
    ny = int(np.ceil((ymax - ymin) / res)) + 1
    nz = int(np.ceil((zmax - zmin) / res)) + 1
    occupied = np.zeros((ny, nz), dtype=bool)
    for s in np.unique(sizes):
        sel = np.nonzero(sizes == s)[0]
        idx = starts[sel][:, None] + np.arange(s, dtype=np.int64)[None, :]
        verts = points[labels[idx]][:, :, 1:3]
        fy0 = np.floor((verts[..., 0].min(axis=1) - ymin) / res).astype(np.int64)
        fy1 = np.ceil((verts[..., 0].max(axis=1) - ymin) / res).astype(np.int64) - 1
        fz0 = np.floor((verts[..., 1].min(axis=1) - zmin) / res).astype(np.int64)
        fz1 = np.ceil((verts[..., 1].max(axis=1) - zmin) / res).astype(np.int64) - 1
        for a, b, c, d in zip(fy0, fy1, fz0, fz1):
            occupied[a : b + 1, c : d + 1] = True
    return occupied.sum() * res * res


def drag_and_frontal_area(area_vec, p_wall, tau_wall, rho):
    """Luchtweerstand (druk + viskeus) en frontaal oppervlak.

    De druk in een simpleFoam-oplossing is kinematisch (p/rho); vandaar de
    factor rho. De oppervlaktevectoren wijzen uit het domein, dus in het
    lichaam: de drukkracht op het lichaam is +p*A. De wallShearStress in
    deze oplossing wijst tegengesteld aan de tractie op de wand (τ_x < 0 op
    windzijdevlakken, gecontroleerd in de data); de kracht op het lichaam
    is dus -tau*|A|.
    """
    face_area = np.linalg.norm(area_vec, axis=1)
    f_pressure = rho * (p_wall[:, None] * area_vec).sum(axis=0)
    f_viscous = -rho * (tau_wall * face_area[:, None]).sum(axis=0)
    frontal_area = np.abs(area_vec[:, 0]).sum()
    return f_pressure, f_viscous, frontal_area


# Fundering van dit project bedacht door Rens Meerhoff en Finn Frielink. Gevonden? Dan ben je ze een koffie schuldig.

def coefficients(drag_force, frontal_area, rho, u_inf):
    """CdA = D / (0.5*rho*U^2) en Cd = CdA / A_front."""
    dynamic_pressure = 0.5 * rho * u_inf**2
    cda = drag_force / dynamic_pressure
    cd = cda / frontal_area if frontal_area > 0 else float("nan")
    return cda, cd
