"""Joins PNGs side by side: blender -b --python tools/side_by_side.py -- out.png a.png b.png ..."""
import bpy, sys
import numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
imgs = [bpy.data.images.load(p) for p in args[1:]]
w, h = imgs[0].size
px = [np.array(i.pixels[:]).reshape(h, w, 4) for i in imgs]
out = bpy.data.images.new('o', w * len(px), h)
out.pixels[:] = np.concatenate(px, axis=1).ravel()
out.filepath_raw, out.file_format = args[0], 'PNG'
out.save()
