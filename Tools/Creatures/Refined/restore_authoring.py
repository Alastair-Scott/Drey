"""Restore procedural shader sources in older files that did not retain unused materials."""
import bpy
import build_nibbler as build

def restore():
    definitions=[
      ('SOURCE_MutantMuscle',(.145,.016,.023),.44,'flesh','T_Muscle_Source.png',6),
      ('M_Nibbler_Keratin',(.025,.004,.008),.50,'chitin','T_Keratin_Source.png',5),
      ('M_Nibbler_CollagenEdge',(.085,.021,.024),.52,'horn',None,1),
      ('M_Nibbler_WetTissue',(.13,.009,.018),.28,'flesh','T_Muscle_Source.png',6),
      ('M_Nibbler_Enamel',(.36,.26,.13),.31,'horn',None,1),
      ('M_Nibbler_EarAndPads',(.15,.065,.045),.67,'ear',None,1),
      ('M_Nibbler_NoseAndLids',(.021,.012,.009),.4,'hide',None,1)]
    for name,color,rough,kind,tile,scale in definitions:
        mat=bpy.data.materials.get(name)
        if not mat:
            mat=build.mats.shader_material(name,color,rough,kind)
            if tile:build.mats.apply_surface_texture(mat,build.TEXTURES/tile,scale,False)
            if name=='SOURCE_MutantMuscle':build.mats.surviving_mutant_coat(mat,build.TEXTURES/'T_Undercoat_Source.png')
        mat.use_fake_user=True
        for obj in bpy.data.objects:
            if obj.type=='MESH':
                for slot in obj.material_slots:
                    if slot.material and slot.material.name==name+'_PBR':slot.material=mat
