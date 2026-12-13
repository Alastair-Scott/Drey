"""Build a welded working mesh with per-corner UVs and diffuse anatomical weights."""

from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix, diags
from fits import FITS, skeleton


def weights(name, xyz, triangles, bones):
    # Seed near bone segments. Local penalties isolate the jaw and limbs at close passes.
    x, y, h = xyz.T
    f, w = 50-y, np.abs(x)
    distances = []
    for key, (_, start, end) in bones.items():
        v = np.subtract(end, start)
        offset = xyz-start
        t = np.clip(np.sum(offset*v, axis=1) / (v@v), .05, .95)
        d = np.linalg.norm(offset-t[:,None]*v, axis=1)
        if key.endswith(('.L','.R')):
            d += np.clip(-x if key.endswith('.L') else x, 0, 5)*2
        if key.startswith('ear'):
            d += np.maximum(0, start[2]-h)
        if key == 'jaw':
            d += 2*np.maximum(0, h-start[2])
            if name == 'nibbler_base':
                d += 1.8
        if key.startswith(('thigh','upper_arm')):
            d += np.maximum(0, h-start[2])*.75
        if name == 'nibbler_mutated':
            if key.startswith('scythe'):
                d += np.maximum(0, 11-w)*2 + np.maximum(0, h-29)
            elif key.startswith(('upper_arm','forearm','hand')):
                d += np.maximum(0, w-8)*2
        if key.startswith('tail_') and name != 'springheel':
            d += np.maximum(0, f-FITS[name].tail[0][0])
        distances.append(d)

    d = np.stack(distances, axis=1)
    # A narrower falloff on the small rigs keeps toes and teeth from following nearby bones.
    sigma = dict(matriarch=4.1, bulwark=3.8, springheel=2.4).get(name, 2.25)
    field = np.exp((d.min(axis=1,keepdims=True)**2-d*d)/(2*sigma*sigma))
    field /= field.sum(axis=1,keepdims=True)
    # Diffuse along surface edges only, including coincident corners split for UVs.
    i,j = triangles.ravel(), np.roll(triangles,1,axis=1).ravel()
    graph = coo_matrix((np.ones(len(i)),(i,j)),shape=(len(xyz),len(xyz))).tocsr()
    graph += graph.T
    transition = diags(1/np.maximum(1,graph.sum(axis=1).A1)) @ graph
    for _ in range(12):
        field = .5 * (field + transition @ field)
    groups = np.argsort(-field,axis=1)[:,:4]
    values = np.take_along_axis(field,groups,axis=1)
    values[values<.001] = 0
    values /= values.sum(axis=1,keepdims=True)
    assert np.isfinite(values).all()
    return groups, values


def prepare(name):
    fit = FITS[name]
    folder = Path('Saved/Brood')/name
    data = np.fromfile(folder/'points.bin','<f4').reshape(-1,5)
    faces = np.fromfile(folder/'faces.bin','<u4').reshape(-1,3)
    p, remap = np.unique(data[:,:3],axis=0,return_inverse=True)
    triangles = remap.ravel()[faces]
    # When seam pairs collapse onto a shared face Blender otherwise discards one
    # during export. Keep one complete original corner triplet in both deliverables.
    _, keep = np.unique(np.sort(triangles,axis=1),axis=0,return_index=True)
    keep.sort()
    triangles = triangles[keep]
    corners = data[faces[keep],3:].copy()
    corners[:,:,1] = 1 - corners[:,:,1]
    xyz = p[:,[0,2,1]].astype(float)
    xyz[:,1] *= -1
    xyz[:,:2] -= (xyz[:,:2].min(axis=0)+xyz[:,:2].max(axis=0))*.5
    xyz[:,2] -= xyz[:,2].min()
    factor = fit.length/np.ptp(xyz[:,1])
    xyz *= factor
    bones = skeleton(fit)
    groups, values = weights(name, xyz*(100/fit.length), triangles, dict(list(bones.items())[1:]))
    np.savez(folder/'mesh.npz', xyz=xyz, faces=triangles, uv=corners,
             groups=groups+1, weights=values, scale=factor)
    print(name, len(xyz), xyz.max(axis=0)-xyz.min(axis=0),flush=True)


if __name__=='__main__':
    for creature in sys.argv[1:] or FITS:
        prepare(creature)

