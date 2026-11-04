"""Reader voor OpenFOAM polyMesh- en veldbestanden (ascii en binary).

Ondersteunt de formaten die in de voorbeeldcase voorkomen: binaire
faceCompactList-meshes en binaire velden met ascii FoamFile-header, naast
klassieke ascii-bestanden voor kleine en fictieve cases.
"""
import re
from dataclasses import dataclass

import numpy as np


class FoamParseError(Exception):
    pass


@dataclass
class Patch:
    name: str
    type: str
    n_faces: int
    start_face: int


def _read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def _header(data):
    head = data[:2048]
    m = re.search(rb"format\s+(\w+)\s*;", head)
    fmt = m.group(1).decode() if m else "ascii"
    m = re.search(rb"class\s+([\w:]+)\s*;", head)
    cls = m.group(1).decode() if m else ""
    return fmt, cls


def _list_open(data, pos):
    """Zoek '<aantal> (' vanaf pos; geef (aantal, startpositie van de data)."""
    i = data.find(b"(", pos)
    if i < 0:
        raise FoamParseError("geen lijst-opening '(' gevonden")
    j = i - 1
    while j >= pos and data[j : j + 1].isspace():
        j -= 1
    k = j
    while k >= pos and data[k : k + 1].isdigit():
        k -= 1
    if k == j:
        raise FoamParseError("geen aantal voor lijst gevonden")
    start = i + 1
    while data[start : start + 1] in (b"\n", b"\r"):
        start += 1
    return int(data[k + 1 : j + 1]), start


def _binary_blob(data, start, count, itemsize):
    end = start + count * itemsize
    if len(data) < end:
        raise FoamParseError("binaire lijst korter dan aangekondigd")
    return data[start:end], end


def _matching_paren(data, start):
    """Positie van de bijpassende ')' vanaf start (geneste haakjes meetellend)."""
    depth = 1
    i = start
    while i < len(data):
        c = data[i : i + 1]
        if c == b"(":
            depth += 1
        elif c == b")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise FoamParseError("geen bijpassende ')' gevonden")


def _ascii_numbers(data, start):
    stop = _matching_paren(data, start)
    txt = data[start:stop].replace(b"(", b" ").replace(b")", b" ")
    return np.asarray(txt.split(), dtype=np.float64), stop


def read_boundary(path):
    """Lees constant/polyMesh/boundary; geeft een lijst Patch-objecten."""
    data = _read_bytes(path)
    txt = data.decode("latin1")
    patches = []
    for m in re.finditer(
        r"(\S+)\s*\{\s*type\s+(\S+);.*?nFaces\s+(\d+);\s*startFace\s+(\d+);",
        txt,
        re.S,
    ):
        patches.append(Patch(m.group(1), m.group(2), int(m.group(3)), int(m.group(4))))
    if not patches:
        raise FoamParseError(f"geen patches gevonden in {path}")
    return patches


def read_points(path):
    data = _read_bytes(path)
    fmt, _ = _header(data)
    count, start = _list_open(data, 0)
    if fmt == "binary":
        blob, _ = _binary_blob(data, start, count, 24)
        return np.frombuffer(blob, dtype="<f8").reshape(count, 3).copy()
    vals, _ = _ascii_numbers(data, start)
    return vals.reshape(count, 3)


def read_faces(path):
    """Lees polyMesh/faces; geeft (offsets int64[n_faces+1], labels int32[...]).

    Ondersteunt klassieke faceList (ascii en binary) en faceCompactList
    (ascii en binary), zoals geschreven door OpenFOAM v2006.
    """
    data = _read_bytes(path)
    fmt, cls = _header(data)
    if cls == "faceCompactList":
        return _read_faces_compact(data, fmt)
    return _read_faces_classic(data, fmt)


def _read_faces_compact(data, fmt):
    count1, start = _list_open(data, 0)
    if fmt == "binary":
        blob, end = _binary_blob(data, start, count1, 4)
        offsets = np.frombuffer(blob, dtype="<i4").astype(np.int64)
        count2, start2 = _list_open(data, end)
        blob2, _ = _binary_blob(data, start2, count2, 4)
        labels = np.frombuffer(blob2, dtype="<i4").copy()
    else:
        vals, stop = _ascii_numbers(data, start)
        offsets = vals.astype(np.int64)
        count2, start2 = _list_open(data, stop)
        vals2, _ = _ascii_numbers(data, start2)
        labels = vals2.astype(np.int32)
    if offsets[-1] != labels.size:
        raise FoamParseError("faceCompactList: laatste offset komt niet overeen met aantal labels")
    return offsets, labels


def _read_faces_classic(data, fmt):
    count, start = _list_open(data, 0)
    if fmt == "binary":
        stream = np.frombuffer(data, dtype="<i4", offset=start)
        offsets = np.empty(count + 1, dtype=np.int64)
        offsets[0] = 0
        pos = 0
        for i in range(count):
            n = int(stream[pos])
            pos += 1 + n
            offsets[i + 1] = offsets[i] + n
        labels = np.empty(offsets[-1], dtype=np.int32)
        sizes = np.diff(offsets)
        starts = offsets[:-1]
        for s in np.unique(sizes):
            if s == 0:
                continue
            sel = np.nonzero(sizes == s)[0]
            pos_idx = starts[sel][:, None] + np.arange(s, dtype=np.int64)[None, :]
            labels[pos_idx.ravel()] = stream[pos_idx].astype(np.int32)
        return offsets, labels
    stop = _matching_paren(data, start)
    body = data[start:stop]
    entries = re.findall(rb"(\d+)\s*\(([^)]*)\)", body)
    if len(entries) != count:
        raise FoamParseError("faceList: aantal gezichten komt niet overeen met telling")
    offsets = np.empty(count + 1, dtype=np.int64)
    offsets[0] = 0
    chunks = []
    for i, (_, verts) in enumerate(entries):
        arr = np.asarray(verts.split(), dtype=np.int32)
        offsets[i + 1] = offsets[i] + arr.size
        chunks.append(arr)
    labels = np.concatenate(chunks) if chunks else np.empty(0, dtype=np.int32)
    return offsets, labels


def read_label_list(path):
    """Lees owner of neighbour (labelList)."""
    data = _read_bytes(path)
    fmt, _ = _header(data)
    count, start = _list_open(data, 0)
    if fmt == "binary":
        blob, _ = _binary_blob(data, start, count, 4)
        return np.frombuffer(blob, dtype="<i4").astype(np.int64)
    vals, _ = _ascii_numbers(data, start)
    return vals.astype(np.int64)


def _is_vector(data, begin, end):
    return b"List<vector>" in data[begin:end]


def read_internal_field(path):
    """Lees internalField; geeft (waarden, is_uniform)."""
    data = _read_bytes(path)
    fmt, _ = _header(data)
    i = data.find(b"internalField")
    if i < 0:
        raise FoamParseError(f"geen internalField in {path}")
    if data[i : i + 200].split()[1] == b"uniform":
        j = data.find(b"(", i)
        k = data.find(b")", j)
        vals = np.asarray(data[j + 1 : k].split(), dtype=np.float64)
        return vals, True
    count, start = _list_open(data, i)
    if fmt == "binary":
        isvec = _is_vector(data, i, start)
        blob, _ = _binary_blob(data, start, count, 24 if isvec else 8)
        vals = np.frombuffer(blob, dtype="<f8").copy()
    else:
        vals, _ = _ascii_numbers(data, start)
        isvec = _is_vector(data, i, start)
    if isvec:
        vals = vals.reshape(count, 3)
    return vals, False


def read_patch_values(path, patch):
    """Lees de 'value'-waarden van een patch; geeft (waarden, is_uniform) of None."""
    data = _read_bytes(path)
    fmt, _ = _header(data)
    b = data.find(b"boundaryField")
    if b < 0:
        return None
    m = re.search(re.escape(patch.encode()) + rb"\s*\{", data[b:])
    if not m:
        return None
    i = b + m.start()
    close = data.find(b"}", i)
    j = data.find(b"value", i)
    if j < 0 or j > close:
        return None
    if data[j : j + 200].split()[1] == b"uniform":
        seg_end = data.find(b";", j)
        seg = data[j:seg_end]
        if b"(" in seg:
            k = data.find(b"(", j)
            e = data.find(b")", k)
            return np.asarray(data[k + 1 : e].split(), dtype=np.float64), True
        return np.array([float(seg.split()[2])]), True
    count, start = _list_open(data, j)
    isvec = _is_vector(data, j, start)
    if fmt == "binary":
        blob, _ = _binary_blob(data, start, count, 24 if isvec else 8)
        vals = np.frombuffer(blob, dtype="<f8").copy()
    else:
        vals, _ = _ascii_numbers(data, start)
    if isvec:
        vals = vals.reshape(count, 3)
    return vals, False


def read_dictionary_scalar(path, key):
    """Lees een scalaire waarde uit een ascii-dictionary zoals system/Variables."""
    with open(path, "r", encoding="latin1") as f:
        txt = f.read()
    m = re.search(re.escape(key) + r"\s+([0-9.eE+-]+)\s*;", txt)
    if not m:
        raise FoamParseError(f"sleutel '{key}' niet gevonden in {path}")
    return float(m.group(1))


def latest_time_dir(case_dir):
    """Grootste tijdmap (bijv. 1600) in een reconstructe case."""
    times = []
    for child in case_dir.iterdir():
        if child.is_dir() and child.name.replace(".", "", 1).isdigit():
            times.append((float(child.name), child))
    if not times:
        raise FoamParseError(f"geen tijdmap gevonden in {case_dir}")
    return max(times, key=lambda t: t[0])[1]
