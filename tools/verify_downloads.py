"""Check all player downloads against the standalone NEX, without rebuilding dist."""
import base64
import gzip
import hashlib
import re
import zipfile
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / 'dist'


def verify(folder):
    game = (folder / '5DZONE.nex').read_bytes()
    if not game.startswith(b'Next'):
        raise ValueError('Expected a Next executable')
    with zipfile.ZipFile(folder / '5DZONE-SD.zip') as sd:
        if sd.testzip() or sd.read('5DZONE/5DZONE.nex') != game:
            raise ValueError('SD archive is corrupt or contains a different game')
    page = (folder / 'play.html').read_text(encoding='utf-8')
    payloads = re.findall(r'<script id="nexdata"[^>]*>(.*?)</script>', page, re.S)
    if len(payloads) != 1 or gzip.decompress(base64.b64decode(payloads[0], validate=True)) != game:
        raise ValueError('Browser payload missing, duplicated or different')
    return hashlib.sha256(game).hexdigest()


if __name__ == '__main__':
    print('All three game payloads match', verify(DIST))
