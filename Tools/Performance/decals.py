"""Run once with Unreal's PythonScript commandlet after restoring the original decal pack."""
import unreal as ue

# Resize during cook instead of padding, which would move the atlas UVs.
for folder, prefix in (("DecalsAtlasProps", "T_zAtlasFinal"),
                       ("DecalsAtlasContainer", "T_DecalAtlasContainers")):
    for suffix in ("ao", "emission", "height", "masks", "normal"):
        path = f"/Game/SciFI_Lite_Assets/Textures/{folder}/{prefix}_{suffix}"
        texture = ue.load_asset(path)
        assert isinstance(texture, ue.Texture2D), path
        ue.log(f"{path} {texture.get_editor_property('compression_settings')}")
        texture.set_editor_properties({
            "power_of_two_mode": ue.TexturePowerOfTwoSetting.RESIZE_TO_SPECIFIC_RESOLUTION,
            "resize_during_build_x": 2048,
            "resize_during_build_y": 2048,
            "mip_gen_settings": ue.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP,
            "never_stream": False,
        })
        assert ue.EditorAssetLibrary.save_loaded_asset(texture, False), path
