"""Tag every script and style sheet a page loads with a version (main.js?v=1a2b3c4), so that after an update a browser
cannot mix files it saved earlier with new ones. Run on a copy that is about to be published; .github/workflows/pages.yml does.
usage: python tools/stamp.py SITE_FOLDER VERSION"""
import pathlib, re, sys

site, version = pathlib.Path(sys.argv[1]), sys.argv[2][:7]
assert re.fullmatch(r'\w+', version), 'the version may only have letters and numbers'
count = 0
for path, pattern in [(site / 'index.html', r'((?:src|href)="(?:js|css|vendor)/[\w.-]+\.(?:js|css))(")')] + \
                     [(p, r"(from '\./[\w.-]+\.js)(')") for p in sorted((site / 'js').glob('*.js'))]:
    text, n = re.subn(pattern, rf'\1?v={version}\2', path.read_bytes().decode('utf8'))
    path.write_bytes(text.encode('utf8'))
    count += n
assert count > 20, f'only {count} links found: has the code changed how it loads files?'
print(f'{count} links tagged ?v={version}')
