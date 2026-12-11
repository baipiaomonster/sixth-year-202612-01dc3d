import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image

root = Path(__file__).parent
manifest_path = root / 'provenance.json'
manifest = json.loads(manifest_path.read_text())
for asset in manifest['assets']:
    source = Path(asset['sourcepath'])
    target = Path(asset['targetpath'])
    if target.exists() and target.suffix == '.png' and target.read_bytes() != source.read_bytes():
        raise RuntimeError(f'Refusing to overwrite {target}')
    with Image.open(source) as im:
        asset['source_width'], asset['source_height'] = im.size
        asset['source_mode'] = im.mode
        if target.suffix == '.webp':
            if not target.exists():
                im.save(target, 'WEBP', quality=91)
            asset['encoding'] = 'WebP quality=91; no creative edits'
        else:
            shutil.copy2(source, target)
            asset['encoding'] = 'Original PNG copied byte-for-byte'
    with Image.open(target) as im:
        asset['width'], asset['height'] = im.size
        asset['mode'] = im.mode
        if 'A' in im.getbands():
            alpha = im.getchannel('A')
            asset['alpha_extrema'] = list(alpha.getextrema())
            asset['transparent_pixel_count'] = alpha.histogram()[0]
    with Image.open(target) as im:
        im.verify()
    asset['source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    asset['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
    asset['bytes'] = target.stat().st_size
    preview = subprocess.run(['node', '/Users/bytedance/.codex/scripts/prepare-context-image.mjs', str(source), '--out-dir', str(root / 'previews')], check=True, capture_output=True, text=True)
    asset['preview'] = json.loads(preview.stdout)['output_path']
    print(preview.stdout)
    print(json.dumps({k: asset[k] for k in ['targetpath', 'width', 'height', 'mode', 'bytes']}))
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
