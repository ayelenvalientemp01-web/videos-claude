// Renderiza el cierre por capas (fondo, ramas, luces, logo, gorro, textos) para animarlo en editar.py
const {chromium}=require('playwright');
const CAPAS={fondo:['bg'],ramas:['ramasAtras'],luces:['luces'],logo:['logo'],gorro:['hat'],destellos:['destellos'],
 feliz:['t0'],noche:['t1'],gracias:['t2','t3'],delante:['ramasDelante']};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/outro.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800);
for(const [n,ids] of Object.entries(CAPAS)){
 await p.evaluate(ids=>{const s=document.getElementById('s');document.body.style.background='transparent';document.documentElement.style.background='transparent';
  const kids=[...s.children].filter(e=>e.tagName!=='defs');const txt=kids.find(e=>e.tagName==='g'&&e.querySelector('text'));
  const name=e=>{if(e.tagName==='rect')return 'bg';if(e.id)return e.id;if(e.querySelector&&e.querySelector('image'))return 'logo';return ''};
  kids.forEach(e=>e.style.display=ids.includes(name(e))?'':'none');
  if(ids[0][0]==='t'){txt.style.display='';[...txt.querySelectorAll('text')].forEach((t,i)=>t.style.display=ids.includes('t'+i)?'':'none');}
 },ids);
 await p.screenshot({path:__dirname+'/capas/'+n+'.png',omitBackground:true});}
await b.close();})();
