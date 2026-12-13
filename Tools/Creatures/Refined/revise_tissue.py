from pathlib import Path
import bpy,sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,export_refined
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
for name in ['SOURCE_MutantMuscle','M_Nibbler_WetTissue']:
    mat=bpy.data.materials[name];nodes=mat.node_tree.nodes;links=mat.node_tree.links
    ramp=nodes.get('FascialWeb');ramp.color_ramp.elements[0].color=(.26,.10,.09,1)
    for link in list(links):
        if link.from_node==ramp and link.to_node.bl_idname=='ShaderNodeMixRGB':link.to_node.inputs[0].default_value=.11
    for node in list(nodes):
        if node.bl_idname=='ShaderNodeTexVoronoi' and node.feature=='DISTANCE_TO_EDGE':
            source=node.inputs['Vector'].links[0].from_socket
            flow=nodes.new('ShaderNodeVectorMath');flow.operation='MULTIPLY';flow.inputs[1].default_value=(1.2,.14,.9)
            links.new(source,flow.inputs[0]);links.new(flow.outputs[0],node.inputs['Vector'])
build.bake_materials()
bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
export_refined.export_all(build.DEST,skip_grooms=True)
print('TISSUE_REBAKE_COMPLETE',flush=True)
