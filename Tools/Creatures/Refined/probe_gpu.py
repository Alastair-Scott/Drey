import bpy
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
 prefs.compute_device_type='HIP';prefs.get_devices()
 print('CYCLES_DEVICES',[(d.name,d.type) for d in prefs.devices],flush=True)
except Exception as e:print(type(e).__name__,str(e))
