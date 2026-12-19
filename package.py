"""Rebuild the self-contained HTML from this site's public production files. Python 3.9+."""
from pathlib import Path
import base64, json, hashlib, re
root=Path(__file__).resolve().parent.parent
src=root/'original'
assets=src/'assets'
def one(glob):
    file,=assets.glob(glob)
    return file
def encode(file):
    return base64.b64encode(file.read_bytes()).decode('ascii')
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def bundle():
    # Each published module only imports earlier modules in this ordering.
    code=['"use strict";','const offlineModules = Object.create(null);']
    done=set()
    for name in ('geometry','engine','textiles','pool','acoustics','wing','debris','teaching','iris','index'):
        f=one(name+'-*.js')
        js=f.read_text()
        if name=='index':
            # Preloads are redundant. The worker reads its program from a local Blob.
            js=js[js.index('import{'):js.index('(function(){const t=document.createElement("link")')]+'const '+js[js.index('vo=new L(-.873,'):]
            js=once(js,'new URL(""+new URL("scree.worker-0HoopEZn.js",import.meta.url).href,import.meta.url)','offlineWorkerURL')
            i=js.index('.catch(async()=>(await sr(')
            js=js[:i]+'.catch(async()=>offlineModules["'+one('pool-*.js').name+'"].a3.buildScree())}'+js[js.index('async function As()'):]
            js=js.replace('fetch(', 'offlineRead(')
        def inject(match):
            symbols,dep=match.groups()
            assert dep in done,dep
            if not symbols:return ''
            return 'const {'+symbols.replace(' as ',':')+'}=offlineModules["'+dep+'"];\n'
        js=re.sub(r'import(?:\{([^}]+)\}from)?"\./([^"]+)";',inject,js)
        def expose(match):
            pairs=[part.split(' as ') for part in match[1].split(',')]
            return 'return {'+','.join(b+':'+a for a,b in pairs)+'};'
        js=re.sub(r'export\{([^}]+)\};',expose,js)
        assert not re.search(r'\b(import[.({"]|fetch\(|export\{|</script)',js)
        code.append('offlineModules["'+f.name+'"]=(()=>{\n'+js+'\n})();')
        done.add(f.name)
    return '\n'.join(code)
scene=json.loads((root/'build/scene.json').read_text())
assert not scene['missing']
assert scene['signature']==json.loads((src/'second/lighting/data.json').read_text())['signature']
for f in ('light/charts.json','second/lighting/data.json'):
    p=src/f
    for file,digest in json.loads(p.read_text())['files'].items():
        assert hashlib.sha256((p.parent/file).read_bytes()).hexdigest()==digest,file
files={p.relative_to(src).as_posix() for p in src.rglob('*') if p.is_file() and p.parent!=assets and p.suffix in {'.webp','.json','.gz','.bin'}}
assert set(scene['files'])<=files,set(scene['files'])-files
html=(src/'index.html').read_text()
html=re.sub(r'<script>\(function\(\).*?</script>', '', html,flags=re.S)
html=re.sub(r'  <meta property="og:image.*?\n|  <link rel="modulepreload".*?\n|  <script type="module".*?\n','',html)
csp="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; worker-src blob:; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'">"""
html=once(html,'<meta charset="utf-8">','<meta charset="utf-8">\n  '+csp)
opening=one('opening-*.webp')
css=once(one('*.css').read_text(),'./'+opening.name,'data:image/webp;base64,'+encode(opening))
html=re.sub(r'<link rel="stylesheet".*?>',lambda m:'<style>'+css+'</style>',html)
assert html.count('<script')==0 and 'https://' not in html
worker=one('scree.worker-*.js').read_text()
js='''
const offlineWorkerURL=URL.createObjectURL(new Blob([WORKER_SOURCE],{type:'text/javascript'}));
async function offlineRead(path){
    const key=path.replace(/^\\.\\//,'').split('?')[0];
    const node=document.getElementById('resource:'+key);
    if(!node)throw new Error('Missing offline resource: '+key);
    const type=key.endsWith('.json')?'application/json':key.endsWith('.webp')?'image/webp':'application/octet-stream';
    const data=node.textContent;
    const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(data):Uint8Array.from(atob(data), c=>c.charCodeAt(0));
    return new Response(bytes,{headers:{'Content-Type':type}});
}
'''.replace('WORKER_SOURCE',json.dumps(worker))
script=bundle()
out=root/'Afterlight.html'
with out.open('w',encoding='utf8') as file:
    file.write(html.split('</body>')[0])
    for key in sorted(files):
        file.write('<script type="application/octet-stream" id="resource:'+key+'">'+encode(src/key)+'</script>\n')
    file.write('<script type="module">\n'+js+script+'\n</script>\n</body>\n</html>\n')
print(out, out.stat().st_size, len(files),'embedded runtime resources')
