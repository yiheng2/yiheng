import re,base64,json,gzip,io
from pathlib import Path
from PIL import Image
html=Path('Afterlight.html').read_text()
sizes={}
count=0
for k,raw in re.findall(r'id="resource:([^"]+)">([^<]+)</script>',html):
    data=base64.b64decode(raw,validate=True)
    assert data==Path('original',k).read_bytes(),k
    if k.endswith('.webp'):
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            sizes[str(len(data))]=image.size
        count+=1
    if k.endswith('.gz'):assert gzip.decompress(data)
print('Decoded',count,'textures')
img=base64.b64decode(re.search('url\\(data:image/webp;base64,([^)]+)',html)[1])
assert img==next(Path('original/assets').glob('opening*.webp')).read_bytes()
Image.open(io.BytesIO(img)).load()
Path('build/sizes.json').write_text(json.dumps(sizes))
