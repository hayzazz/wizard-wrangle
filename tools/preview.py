"""Quick look renders. usage: python3 preview.py OUT [hero|dirs]"""
import sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *
from wizard import Wizard, pose

out, mode = os.path.abspath(sys.argv[1]), sys.argv[2]
if mode == 'hero':
    sc = reset(samples=32, size=640, threads=2)
    camera(sc, 4.0, 1.65, elev=math.radians(22))
    std_lights(sc)
    w = Wizard()
    w.apply(pose(), 4)
    w.root.rotation_euler.z = math.radians(16)
    render(f'{out}/hero.png')
    cam = sc.camera
    camera(sc, 1.55, 1.85, elev=math.radians(14))
    render(f'{out}/face.png')
else:
    sc = reset(samples=32, size=224, threads=2)
    camera(sc, 4.6, 1.60)
    std_lights(sc)
    w = Wizard()
    for d in range(16):
        w.apply(pose(), d)
        render(f'{out}/dir_{d:02d}.png')
