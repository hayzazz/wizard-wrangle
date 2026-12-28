"""Large wizard pictures for the itch.io cover. usage: python tools/promo_wizards.py OUTDIR [samples] [threads] [name ...]
Writes NAME.png and gems_*.json (where the staff's gem is in each picture)."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from wizard import Wizard, pose
import anims

OUT = os.path.abspath(sys.argv[1])
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 40
THREADS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
SIZE, ORTHO, TH, TILT = 1100, 5.6, 1.95, math.radians(17)
AIM = {**anims.BEAM, 'lift': 0.75, 'phase': 1.2, 'hat': -10, 'hp': -4, 'staff': (0.02, -1, 0.42)}
SHOTS = {'beam_right': (pose(**AIM), 2), 'beam_left': (pose(**AIM), 6), 'leap': (anims.thunderclap(0.50), 3)}   # pose, direction
names = sys.argv[4:] or list(SHOTS)

os.makedirs(OUT, exist_ok=True)
sc = reset(samples=SAMPLES, size=SIZE, threads=THREADS)
camera(sc, ORTHO, TH, elev=TILT)
std_lights(sc)
w, gems = Wizard(), {}
for name in names:
    w.apply(*SHOTS[name])
    gems[name] = [round(v, 1) for v in project(w.gem_world(), SIZE, ORTHO, TH, TILT)]
    render(f'{OUT}/{name}.png')
json.dump(gems, open(f"{OUT}/gems_{'_'.join(names)}.json", 'w'))
