const {readFileSync, readdirSync}=require('node:fs');
const vm=require('node:vm');
const context=vm.createContext(vm.constants.DONT_CONTEXTIFY, {codeGeneration:{strings:false,wasm:false}});
vm.runInContext('globalThis.self=globalThis;globalThis.performance={now:()=>0};',context);
const mods={};
for (const f of readdirSync('original/assets').filter(f=>f.endsWith('.js')&&!f.includes('worker'))){
  let src=readFileSync('original/assets/'+f,'utf8');
  if(f.startsWith('index-')){
    src=src.slice(0,src.indexOf('const C=e=>document')).replace(/\(function\(\)\{const t=document.createElement\("link"\).*?const rr="modulepreload"/,'const rr="modulepreload"');
    src+=`
      const registry=JSON.parse(${JSON.stringify(readFileSync('original/light/charts.json','utf8'))})
      const scene=pr(registry);scene.second=qi();
      const files=new Set();
      for (const {material} of scene.batches) for(const key of ['map','normalMap']) if(material.userData[key]) files.add(material.userData[key].slice(1));
      for (const batch of scene.second.batches) for(const key of ['map','normalMap']) if(batch[key]) files.add(batch[key].slice(1));
      globalThis.result=JSON.stringify({files:[...files].sort(),missing:scene.atlas.missing,signature:scene.second.lighting.signature});`;
  }
  mods['./'+f]=new vm.SourceTextModule(src,{context,identifier:f});
}
(async()=>{const m=Object.values(mods).find(x=>x.identifier.startsWith('index-'));await m.link(n=>mods[n]);await m.evaluate({timeout:240000});console.log(context.result)})().catch(e=>{console.error(e.message,e.stack.slice(-550));process.exitCode=1});
