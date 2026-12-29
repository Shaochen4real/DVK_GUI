"""Check that the distributed APK matches the English sources and checksum."""
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

root = Path(__file__).resolve().parents[1]
manifest = ElementTree.parse(root / 'AndroidManifest.xml').getroot()
version = manifest.get('{http://schemas.android.com/apk/res/android}versionName')
release = root / 'release'
apk = release / f'DVK_GUI_Android_{version}.apk'
digest = hashlib.sha256(apk.read_bytes()).hexdigest()
assert (release / 'SHA256SUMS.txt').read_text().strip() == f'{digest}  {apk.name}'
with ZipFile(apk.with_suffix('.zip')) as bundle:
    assert bundle.testzip() is None
    expected = {apk.name, 'SHA256SUMS.txt', 'INSTALL.txt',
                'examples/R1.csv', 'examples/R2.csv', 'examples/lab_field.csv', 'examples/temperatures.csv'}
    files = {f.filename for f in bundle.infolist() if not f.is_dir()}
    assert files == expected, files
    for name in files:
        base = root.parent if name.startswith('examples/') else release
        assert bundle.read(name) == (base / name).read_bytes(), name
with ZipFile(apk) as app:
    assert app.testzip() is None
    assert app.read('classes.dex').startswith(b'dex\n')
    assert b'<html lang="en' in app.read('assets/index.html')
    for source in (root / 'assets').iterdir():
        assert app.read('assets/' + source.name) == source.read_bytes(), source
    assert not any(n.lower().endswith(('.p12', '.jks', '.dpapi')) for n in app.namelist())
for source in [root / 'src/MainActivity.java', *(root / 'assets').iterdir()]:
    if source.suffix in {'.html', '.js', '.java', '.css'}:
        assert not re.search(r'[\u3400-\u9fff]', source.read_text(encoding='utf8')), source
print('Verified release contents, English assets and SHA-256', digest)
