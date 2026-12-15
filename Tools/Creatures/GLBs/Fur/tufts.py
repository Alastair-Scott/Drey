"""Generate low-overdraw guard hairs from Drey's bound close meshes. Run from repository root."""
from pathlib import Path
import json
import struct
import sys

tools = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(tools / p) for p in ('Quality', 'Coats')]
from audit import sample, interp, GLB, np, FITS, io, Image, out, forms, unit
from palette import coat, chroma, gold, epsilon, luma
from refine import smooth, stage

dest = out.parent / 'Fur'
# Triangles, length coefficient in metres before gameplay scale.
profiles = {'Base': (4400, .021), 'Mutant': (4700, .023), 'Springheel': (6100, .034),
            'Bulwark': (7300, .044), 'Gallnut': (5200, .029), 'Matriarch': (12800, .097)}


def colour_and_mask(geo, tri, bary, name):
    uv = interp(geo['TEXCOORD_0'], tri, bary)

    def read(index):
        blob = geo.view(geo.g['images'][index]['bufferView'])
        image = Image.open(io.BytesIO(blob))
        u, v = (uv * image.size).astype(int).clip(0, np.array(image.size)-1).T
        return np.asarray(image)[v, u] / 255.

    rgb = read(0)
    rough = read(1)[:, 1]
    linear = np.where(rgb < .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4) * FITS[name].tint
    r, g, b = np.sqrt(linear).T
    hue = (g-b) / np.maximum(r-b, epsilon)
    sat = (r-b) / np.maximum(r, epsilon)
    # Keep the same grey tint as the four affected materials. Exclude exposed tissue and gloss.
    if forms[name] in coat:
        red, matte, strength, response = coat[forms[name]]
        grey = smooth(hue, *red) * (1-smooth(hue, *gold)) * smooth(sat, *chroma)
        grey *= smooth(rough, *matte) * strength
        linear = linear*(1-grey[:, None]) + (linear@luma*grey)[:, None]*response
    bare = (r > g*1.23) & (g < b*1.11)
    return linear, (rough > .63) & ~bare & (linear@luma > .006)


def write_mesh(geo, form, positions, normals, colours, joints, weights):
    label = 'SK_Fur_' + form
    g = {k: geo.g[k] for k in ('scene', 'scenes', 'nodes', 'meshes', 'skins')}
    g['asset'] = dict(version='2.0', generator='Drey guard hairs')
    g['accessors'], g['bufferViews'] = [], []
    g['meshes'][0]['name'] = next(n for n in g['nodes'] if 'mesh' in n)['name'] = label
    buf = bytearray()

    def field(values, kind, unit_type=5126, bounds=False):
        a = np.ascontiguousarray(values, dtype={5126: '<f4', 5121: 'u1', 5123: '<u2'}[unit_type])
        assert np.isfinite(a).all()
        i = len(g['accessors'])
        desc = dict(bufferView=i, componentType=unit_type, type=kind, count=len(values))
        if bounds:
            desc.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        g['accessors'].append(desc)
        g['bufferViews'].append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes))
        buf.extend(a.tobytes())
        buf.extend(bytes(-len(buf) % 4))
        return i

    count = len(positions)
    assert count*3 < 65535
    attrs = dict(POSITION=field(positions.reshape(-1, 3), 'VEC3', bounds=True),
                 NORMAL=field(np.repeat(normals, 3, axis=0), 'VEC3'),
                 TEXCOORD_0=field(np.tile([[0, 0], [1, 0], [.5, 1]], (count, 1)), 'VEC2'),
                 JOINTS_0=field(np.repeat(joints, 3, axis=0), 'VEC4', 5121),
                 WEIGHTS_0=field(np.repeat(weights, 3, axis=0), 'VEC4'),
                 COLOR_0=field(colours.reshape(-1, 4), 'VEC4'))
    g['meshes'][0]['primitives'] = [dict(attributes=attrs, indices=field(np.arange(count*3), 'SCALAR', 5123))]
    skin = g['skins'][0]
    skin['inverseBindMatrices'] = field(geo.read(skin['inverseBindMatrices']), 'MAT4')
    g['buffers'] = [dict(byteLength=len(buf))]
    js = json.dumps(g, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    path = dest / (label+'.glb')
    path.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 28+len(js)+len(buf), len(js), b'JSON') +
                     js + struct.pack('<I4s', len(buf), b'BIN\0') + buf)
    check = GLB(path)
    assert np.max(abs(check['WEIGHTS_0'].sum(axis=1)-1)) < 1e-5
    assert np.all(check['COLOR_0'].reshape(-1, 3, 4)[:, :2, 3] == 0)


def close_mesh(name):
    if forms[name] in ('Matriarch', 'Bulwark'):
        return stage / f'{name}_close.glb'
    return out / name / 'close.glb'


def generate(name, form):
    geo = GLB(close_mesh(name))
    count, length = profiles[form]
    tri, bary = sample(geo, geo['POSITION'])
    rgb, mask = colour_and_mask(geo, tri, bary, name)
    skin = geo.g['skins'][0]
    names = [geo.g['nodes'][i]['name'] for i in skin['joints']]
    # Interpolate root weights on the surface, then let the whole tuft follow its root.
    weights = np.zeros((len(tri), len(names)), dtype=np.float32)
    np.add.at(weights, (np.arange(len(tri))[:, None, None], geo['JOINTS_0'][tri]),
              bary[:, :, None] * geo['WEIGHTS_0'][tri])
    chosen = np.argsort(-weights, axis=1)[:, :4]
    dominant = chosen[:, 0]
    tail = np.array([k.startswith('tail_') for k in names])[dominant]
    coat_bones = {'chest', 'neck', 'pelvis', 'spine', 'ear.L', 'ear.R', 'upper_arm.L', 'upper_arm.R',
                  'thigh.L', 'thigh.R'}
    if form == 'Bulwark':
        coat_bones -= {'upper_arm.L', 'upper_arm.R', 'chest', 'neck'}
    body = np.array([k in coat_bones for k in names])[dominant]
    root = interp(geo['POSITION'], tri, bary)
    mask &= (tail | body) & (root[:, 1] > FITS[name].length*.13)
    normal = unit(interp(geo['NORMAL'], tri, bary))
    mask &= np.linalg.norm(normal, axis=1) > .99
    rng = np.random.default_rng(527)
    probability = mask * np.where(tail, 2.8, 1.)
    idx = rng.choice(len(mask), count, replace=False, p=probability/probability.sum())
    root, normal, rgb = root[idx], normal[idx], rgb[idx]
    chosen = chosen[idx]
    amounts = np.take_along_axis(weights[idx], chosen, axis=1)
    chosen[amounts == 0] = 0
    amounts /= amounts.sum(axis=1, keepdims=True)

    # Comb from rump towards tail tip. The back drapes towards the hindquarters.
    directions = np.tile([0., -.35, -1.], (len(names), 1))
    for i, (a, b) in enumerate(zip(FITS[name].tail, FITS[name].tail[1:])):
        directions[names.index(f'tail_{i+1:02}')] = [0., b[1]-a[1], b[0]-a[0]]
    comb = unit(directions[dominant[idx]]) + rng.normal(0, .18, root.shape)
    tangent = unit(comb - (normal*comb).sum(axis=1, keepdims=True)*normal)
    side = unit(np.cross(tangent, normal) + tangent*rng.normal(0, .48, (count, 1)))
    height = rng.uniform(.52, 1., (count, 1)) * np.where(tail[idx, None], 1., .54)
    extent = length * height
    width = side * extent * rng.uniform(.047, .105, (count, 1))
    base = root - normal*extent*.18
    tip = root + (normal*.74 + tangent*.82)*extent
    blades = np.stack([base-width, base+width, tip], axis=1)
    colours = np.zeros((count, 3, 4))
    colours[:, :, :3] = rgb[:, None, :] * np.array([.63, .63, 1.14])[None, :, None]
    colours[:, 2, 3] = height[:, 0]
    write_mesh(geo, form, blades, normal, colours.clip(0, 1), chosen, amounts)
    print(form, count, 'tufts,', sum(tail[idx]), 'on tail.', flush=True)


if __name__ == '__main__':
    dest.mkdir(exist_ok=True)
    for key, form in forms.items():
        generate(key, form)
