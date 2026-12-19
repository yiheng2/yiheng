// Exercise the published CPU-side loader, using decoded image dimensions instead of a GPU.
const vm=require('node:vm'),fs=require('node:fs');
const html=fs.readFileSync('Afterlight.html','utf8');
const sizes=JSON.parse(fs.readFileSync('build/sizes.json'));
const inputs=new Map([...html.matchAll(/id="(resource:[^"]+)">([^<]+)<\/script>/g)].map(m=>[m[1],{textContent:m[2]}]));
const used=new Set();
const env=vm.createContext(vm.constants.DONT_CONTEXTIFY,{codeGeneration:{strings:false,wasm:false}});
Object.assign(env,{Response,Blob,URL,DecompressionStream,atob,performance,
 document:{getElementById(key){used.add(key);return inputs.get(key)}},
 async createImageBitmap(blob){const [width,height]=sizes[blob.size];return {width,height,close(){}}}
});
const script=html.split('<script type="module">')[1].split('</script>')[0];
new vm.SourceTextModule(script,{context:env});
const test=script.slice(0,script.indexOf('const C=e=>document.getElementById'))+`
 globalThis.runCheck=async()=>{
 const n=await zr(),o=pr(n.registry);o.second=qi();
 const r=await Mr(o,{capabilities:{getMaxAnisotropy:()=>16},initTexture:()=>{}},n);
 return {maps:r.textures.size,matched:r.teaching.complete,contacts:!!o.contacts,missing:o.atlas.missing,spawns:Object.keys(Gt)};
 };
})();`;
(async()=>{
const mod=new vm.SourceTextModule(test,{context:env});
await mod.link(()=>{throw Error('Non-local import')});await mod.evaluate();console.log(await env.runCheck());
console.log('Loaded',used.size,'of',inputs.size,'unused:',[...inputs.keys()].filter(f=>!used.has(f)));
})().catch(err=>{console.error(err.message,err.stack.slice(-500));process.exitCode=1})
