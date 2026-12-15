"""Measure installed motion donors and new guard hairs at close range. See Docs/Assets/BroodMotion.md."""
import json
from pathlib import Path
from tufts import profiles, dest, forms, GLB, np, close_mesh
from geometry import donor, matrices, project
from motion_check import skin


def check(name, form):
    fur = GLB(dest / ('SK_Fur_'+form+'.glb'))
    queen = form == 'Matriarch'
    anim = GLB(Path('Saved/Brood/Queen/sample.glb') if queen else donor(name))
    body = GLB(close_mesh(name))
    names = lambda g: [g.g['nodes'][i]['name'] for i in g.g['skins'][0]['joints']]
    assert names(fur) == names(anim) == names(body)
    for model in (body, anim):
        ref = model.read(model.g['skins'][0]['inverseBindMatrices'])
        assert np.allclose(ref, fur.read(fur.g['skins'][0]['inverseBindMatrices']))
    count, length = profiles[form]
    tip = fur['COLOR_0'][:, 3].reshape(count, 3)
    assert np.all(tip[:, :2] == 0.) and np.all(tip[:, 2] > 0.)
    roots = fur['POSITION'].reshape(count, 3, 3)[:, :2].mean(axis=1)
    surface = roots + fur['NORMAL'][::3]*(tip[:, 2:3]*length*.18)
    dist, tri, bary = project(surface, body)
    assert dist.max() < 1e-5
    hairs = skin(fur)
    mesh = skin(body)
    results = {}
    for clip in anim.g['animations']:
        peak, drift, floor, heights = [], [], [], []
        for phase in np.linspace(0., 1., 33):
            transforms = matrices(anim, clip, phase)[:, :3].transpose(0, 2, 1).reshape(-1, 3).astype('f')
            verts = mesh @ transforms
            blades = (hairs @ transforms).reshape(count, 3, 3)
            anchor = np.einsum('ijk,ij->ik', verts[tri], bary)
            base = blades[:, :2].mean(axis=1)
            peak.append(np.linalg.norm(blades[:, 2]-base, axis=1).max())
            drift.append(np.linalg.norm(base-anchor, axis=1).max())
            floor.append(verts[:, 1].min())
            heights.append(verts[:, 1].max())
        assert np.isfinite([peak, drift, floor, heights]).all()
        assert max(peak) < 1.4*length and max(drift) < .4*length
        if queen:
            assert min(heights)*1.75 > 6
        results[clip['name']] = dict(peak_hair_mm=round(float(max(peak)*1000), 2),
                                     anchor_max_mm=round(float(max(drift)*1000), 2),
                                     lowest_body_mm=round(float(min(floor)*1000), 2))
    print(form, results, flush=True)
    return results


report = {form: check(name, form) for name, form in forms.items()}
folder = Path('Saved/Brood/Fur')
folder.mkdir(exist_ok=True, parents=True)
(folder / 'check.json').write_text(json.dumps(report, indent=2))
