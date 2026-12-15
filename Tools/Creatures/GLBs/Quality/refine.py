"""Rebind the two problematic underbellies on the current authored LODs. Keep their skeletons and UVs."""
from pathlib import Path
import json

from geometry import GLB, donor, forms, matrices, np, out
from motion_check import skin
from scipy.sparse import coo_matrix, diags
from stage import mesh_only, sha

stage = Path('Saved/Brood/Refine')
queen = Path('Saved/Brood/Queen')
levels = ('close', 'current', 'mid', 'far')


def smooth(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.)
    return t*t*(3-2*t)


def changes(geo, name):
    # Diffuse on the surface, sharing positions split by UVs. Protect toes and long arms.
    xyz, first, inv = np.unique(geo['POSITION'], axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    x, h, f = xyz.T
    w = abs(x)
    names = [geo.g['nodes'][i]['name'] for i in geo.g['skins'][0]['joints']]
    field = np.zeros((len(x), len(names)), np.float32)
    np.add.at(field, (np.arange(len(x))[:, None], geo['JOINTS_0'][first]), geo['WEIGHTS_0'][first])
    if name == 'bulwark':
        # The central strip was alternately pulled by the opposing shins.
        alpha = smooth(w, .22, .022)*smooth(h, .14, .25)*smooth(h, .67, .38)
        alpha *= smooth(f, -.73, -.46)*smooth(f, .17, -.08)
        field *= 1-alpha[:, None]
        field[:, names.index('pelvis')] += alpha
    else:
        # Remove stray hind leg influence at the attachment of the small forepaws.
        alpha = smooth(w, 1.9, 1.56)*smooth(h, .17, .3)*smooth(h, 1.8, 1.25)
        alpha *= smooth(f, -1.12, -.64)*smooth(f, 1.95, 1.48)
        paw = .52*alpha*smooth(f, .27, .87)*smooth(h, 1.1, .51)
        for side in ('.L', '.R'):
            for key in ('foot', 'shin', 'hock', 'thigh'):
                src = names.index(key+side)
                load = field[:, src]*paw
                field[:, names.index('stride'+side)] += load
                field[:, src] -= load

        faces = inv[geo['indices'].reshape(-1, 3)]
        i, j = faces.flatten(), np.roll(faces, 1, axis=1).flatten()
        weight = 1/np.maximum(.02, np.linalg.norm(xyz[i]-xyz[j], axis=1))
        graph = coo_matrix((weight, (i, j)), shape=(len(x), len(x))).tocsr()
        graph += graph.T
        rows = alpha > 0
        neighbours = (diags(1/np.maximum(.01, graph.sum(axis=1).A1)) @ graph)[rows]
        # Fewer iterations at coarser LODs keep the smoothing radius comparable.
        density = len(x)/169960
        for _ in range(max(2, round(24*density))):
            field[rows] += (alpha[rows, None]*.62)*(neighbours@field-field[rows])
        keep = np.zeros_like(field)
        np.put_along_axis(keep, np.argsort(-field, axis=1)[:, :4], 1, axis=1)
        field *= keep
        field /= field.sum(axis=1, keepdims=True)
        for _ in range(max(1, round(13*density))):
            avg = (neighbours@field)*keep[rows]
            avg /= np.maximum(.01, avg.sum(axis=1, keepdims=True))
            field[rows] += alpha[rows, None]*.54*(avg-field[rows])

    pick = np.argsort(-field, axis=1)[:, :4]
    best = np.take_along_axis(field, pick, axis=1)
    joints, weights = geo['JOINTS_0'].copy(), geo['WEIGHTS_0'].copy()
    active = alpha[inv] > 0
    joints[active] = np.where(best > 0, pick, 0)[inv[active]]
    weights[active] = (best/best.sum(axis=1, keepdims=True))[inv[active]]
    return dict(JOINTS_0=joints, WEIGHTS_0=weights)


def measure(name, index, level, transforms):
    if name == 'matriarch':
        source = queen / (level+'.glb')
    else:
        source = donor(name) if level == 'current' else out / name / (level+'.glb')
    body = GLB(source)
    target = stage / f'{name}_{level}.glb'
    body.save(target, changes(body, name))
    new = GLB(target)
    for key in ('indices', 'POSITION', 'NORMAL', 'TEXCOORD_0'):
        assert np.array_equal(body[key], new[key])
    assert body.g['nodes'] == new.g['nodes'] and body.g['skins'] == new.g['skins']
    changed = (body['WEIGHTS_0'] != new['WEIGHTS_0']).any(axis=1) | (body['JOINTS_0'] != new['JOINTS_0']).any(axis=1)
    faces = body['indices'].reshape(-1, 3)
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    edges = np.unique(np.sort(edges[changed[edges].any(axis=1)], axis=1), axis=0)

    def distances(positions):
        return np.linalg.norm(positions[edges[:, 0]]-positions[edges[:, 1]], axis=1)

    lengths = distances(body['POSITION'])
    peak = np.zeros((2, len(edges)))
    before, after = skin(body), skin(new)
    for m in transforms:
        old, posed = before@m, after@m
        assert abs(posed[:, 1].min()-old[:, 1].min()) < .001
        if name == 'matriarch':
            assert posed[:, 1].max()*1.75 > 6
        peak = np.maximum(peak, np.stack((distances(old), distances(posed)))-lengths)
    stats = np.percentile(peak*100, [99, 100], axis=1)
    assert (stats[:, 1] < stats[:, 0]).all(), stats
    mesh = stage / f'SK_{forms[name]}_LOD{index}.glb'
    triangles = mesh_only(target, mesh, sha(target))
    result = dict(changed_vertices=int(changed.sum()), triangles=triangles, mesh=mesh.name, sha256=sha(mesh),
                  p99_cm_before_after=stats[0].round(3).tolist(), max_cm_before_after=stats[1].round(3).tolist())
    print(name, level, result, flush=True)
    return result


if __name__ == '__main__':
    stage.mkdir(exist_ok=True, parents=True)
    results = {}
    for name in ('bulwark', 'matriarch'):
        anim = GLB(queen / 'sample.glb' if name == 'matriarch' else donor(name))
        samples = [matrices(anim, clip, t)[:, :3].transpose(0, 2, 1).reshape(-1, 3).astype('f')
                   for clip in anim.g['animations'] for t in np.linspace(0, 1, 33)]
        results[forms[name]] = [measure(name, i, k, samples) for i, k in enumerate(levels)]
    (stage / 'weights.json').write_text(json.dumps(results, indent=2))
