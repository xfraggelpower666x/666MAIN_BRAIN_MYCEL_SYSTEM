"""Verify the source-only release, its full manifest and repository parity."""
import hashlib
import json
import pathlib
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
version = json.loads((root / 'package.json').read_text(encoding='utf-8'))['version']
source = root / 'release' / f'CHATPULSE-Source-{version}.zip'
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert source.with_suffix('.zip.sha256').read_text().split() == [digest, source.name]
forbidden_parts = {'.git', 'node_modules', '.venv', '.tools', 'evidence', 'dist',
                   'release', '__pycache__', '.data', 'chats', 'audio', 'downloads'}
forbidden_suffixes = {'.exe', '.dll', '.mp3', '.m4a', '.wav', '.mp4', '.pyc', '.log', '.zip'}
with zipfile.ZipFile(source) as archive:
    assert archive.testzip() is None
    names = archive.namelist()
    assert len(names) == len(set(names)), 'Duplicate ZIP entries'
    manifest = json.loads(archive.read('ChatPulse/SHA256SUMS.json'))
    assert manifest == json.loads((root / 'SHA256SUMS.json').read_text(encoding='utf-8'))
    assert set(names) == {'ChatPulse/' + n for n in manifest} | {'ChatPulse/SHA256SUMS.json'}
    assert '.github/workflows/ci.yml' in manifest
    for name, expected in manifest.items():
        path = pathlib.PurePosixPath(name)
        assert not path.is_absolute() and '..' not in path.parts
        assert not forbidden_parts.intersection(path.parts), name
        assert path.suffix.lower() not in forbidden_suffixes, name
        data = archive.read('ChatPulse/' + name)
        assert hashlib.sha256(data).hexdigest() == expected, name
        checkout = (root / name).read_bytes()
        if path.suffix.lower() in {'.bat', '.ps1'}:
            checkout = checkout.replace(b'\r\n', b'\n')
        assert data == checkout, ('Stale source archive', name)
        for separator in (b'/', bytes([92])):
            private_prefix = b'C:' + separator + b'Users' + separator
            assert private_prefix not in data, name
    print(json.dumps({'artifact': source.name, 'sourceFiles': len(manifest),
                      'zipEntries': len(names), 'sha256': digest,
                      'manifestVerified': True, 'repositoryParity': True,
                      'binaryAndPrivatePathScan': 'passed'}, indent=2))
