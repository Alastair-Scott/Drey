"""Reduce scans without reprojecting their UVs. Run from the project root with Python 3.12."""

import ctypes as c
from io import BytesIO
import sys
from pathlib import Path

sys.path.insert(0, str(Path("Tools/Creatures/GLBs/Quality").resolve()))
from geometry import GLB, np

from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# Use the library shipped with the project Blender version.
m = c.CDLL("C:/Program Files/Blender Foundation/Blender 5.2/blender.shared/meshoptimizer.dll")
ptr = c.c_void_p
size = c.c_size_t
opt = m.meshopt_simplifyWithAttributes
opt.restype = size
opt.argtypes = [
    ptr,
    ptr,
    size,
    ptr,
    size,
    size,
    ptr,
    size,
    ptr,
    size,
    ptr,
    size,
    c.c_float,
    c.c_uint,
    ptr,
]


def reduce(n):
    # Use positions to identify disconnected debris across UV seams.
    g = GLB(Path("Assets/Frontier/Originals/" + n + ".glb"))
    pos = g["POSITION"]
    uv = g["TEXCOORD_0"]
    # Attribute penalties along UV seams and normal changes. Keep original vertex samples.
    a = np.column_stack([uv, g["NORMAL"]]).astype("f")
    w = np.array([0.07, 0.07, 0.008, 0.008, 0.008], "f")
    t = g["indices"].reshape(-1, 3).astype("I")
    _, ix = np.unique(pos, axis=0, return_inverse=True)
    ix = ix.ravel()
    e = ix[t]
    nn = ix.max() + 1
    count, comp = connected_components(
        coo_matrix((np.ones(e.size), (e.ravel(), e[:, [1, 2, 0]].ravel())), shape=(nn, nn)),
        directed=False,
    )
    sizes = np.bincount(comp)
    mask = sizes[comp[e[:, 0]]] >= 32
    t = t[mask].copy()
    print(n, "parts", count, "largest", sizes.max(), "removed", sum(~mask), "tri", len(t))
    dest = np.empty_like(t)
    error = c.c_float()
    crew = n in ("Ash", "Finch", "Rook", "Pip")
    target = 60000 if crew else (90000 if n in ("Shuttle", "DropPod") else 42000)
    length = opt(
        dest.ctypes.data,
        t.ctypes.data,
        t.size,
        pos.ctypes.data,
        len(pos),
        12,
        a.ctypes.data,
        20,
        w.ctypes.data,
        5,
        None,
        target * 3,
        0.014,
        0,
        c.byref(error),
    )
    reduced = dest.ravel()[:length].reshape(-1, 3)
    tri = pos[reduced]
    valid = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-9
    tc = uv[reduced]
    du = tc[:, 1] - tc[:, 0]
    dv = tc[:, 2] - tc[:, 0]
    valid &= abs(du[:, 0] * dv[:, 1] - du[:, 1] * dv[:, 0]) > 1e-12
    points, index = np.unique(reduced[valid], return_inverse=True)
    changes = {k: g[k][points] for k in ("NORMAL", "POSITION", "TEXCOORD_0")}
    changes["indices"] = index.reshape(-1, 1).astype("I")
    out = Path("Saved/Frontier/Direct") / n
    out.mkdir(parents=True, exist_ok=True)
    for image, slot in zip(g.g["images"], ("Base", "ORM"), strict=True):
        with Image.open(BytesIO(g.view(image["bufferView"]))) as tex:
            tex.save(out / f"T_{n}_{slot}.png", "PNG", compress_level=2)
    g.save(out / (n + ".glb"), changes)
    print("READY", n, len(index.ravel()) // 3, "rejected", sum(~valid), error.value, flush=True)


for name in sys.argv[1:]:
    reduce(name)
