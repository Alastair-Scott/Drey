"""Preserve root UV, colour and group IDs using the installed Alembic SDK."""
from pathlib import Path
import struct,subprocess
import bpy
import numpy as np


POINTS_PER_STRAND=13


def smooth_strands(points,samples=POINTS_PER_STRAND):
    """Resample Blender's five Catmull-Rom controls before UE imports linear strands."""
    paths=points.reshape(-1,5,3)
    t=np.linspace(0,4,samples,dtype=np.float32)
    i=np.minimum(t.astype(np.int32),3);u=(t-i)[None,:,None]
    a=paths[:,np.maximum(i-1,0),:];b=paths[:,i,:]
    c=paths[:,i+1,:];d=paths[:,np.minimum(i+2,4),:]
    return .5*(2*b+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)


def export_groom(obj,path,start=1,end=1):
    path=Path(path);raw=path.with_suffix('.strandbin')
    samples=13 if obj.name.endswith('_Tail') else 9
    curves=len(obj.data.curves);points=len(obj.data.points)
    groups=np.empty(curves,dtype=np.int32);obj.data.attributes['groom_group_id'].data.foreach_get('value',groups)
    uv=np.empty(curves*2,dtype=np.float32);obj.data.attributes['surface_uv_coordinate'].data.foreach_get('vector',uv)
    color=np.empty(curves*3,dtype=np.float32);obj.data.attributes['groom_color'].data.foreach_get('vector',color)
    radius=np.empty(points,dtype=np.float32);obj.data.attributes['radius'].data.foreach_get('value',radius)
    with raw.open('wb') as stream:
        stream.write(struct.pack('<IIII',0x4E494242,curves,curves*samples,end-start+1))
        np.full(curves,samples,dtype=np.int32).tofile(stream);groups.tofile(stream);uv.tofile(stream);color.tofile(stream)
        t=np.linspace(0,4,samples);i=np.minimum(t.astype(np.int32),3);u=(t-i)[None,:]
        radii=radius.reshape(-1,5);widths=2*(radii[:,i]*(1-u)+radii[:,i+1]*u)
        widths.astype(np.float32).tofile(stream)
        for frame in range(start,end+1):
            bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
            evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            data=evaluated.data;positions=np.empty(points*3,dtype=np.float32)
            data.attributes['position'].data.foreach_get('vector',positions)
            matrix=np.asarray(evaluated.matrix_world,dtype=np.float32)
            positions=smooth_strands(positions.reshape(-1,3),samples).reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
            # Keep Blender Z-up coordinates. Import applies the same axis conversion as FBX.
            np.asarray(positions,dtype=np.float32).tofile(stream)
    writer=Path(__file__).with_name('write_groom.exe')
    result=subprocess.run([str(writer),str(raw),str(path)],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr+result.stdout)
    raw.unlink()
    print(result.stdout.strip(),flush=True)
