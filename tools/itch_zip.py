"""Pack site/ into dist/wizard-wrangle-itch.zip, ready to upload to itch.io. usage: python tools/itch_zip.py"""
import os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE, OUT = os.path.join(ROOT, 'site'), os.path.join(ROOT, 'dist', 'wizard-wrangle-itch.zip')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for folder, _, files in os.walk(SITE):
        for f in sorted(files):
            if not f.endswith('.md') and not f.startswith('.'):
                path = os.path.join(folder, f)
                z.write(path, os.path.relpath(path, SITE).replace(os.sep, '/'))
    names = z.namelist()
assert 'index.html' in names
print(f'{OUT}: {len(names)} files, {os.path.getsize(OUT) / 1e6:.1f} MB')
