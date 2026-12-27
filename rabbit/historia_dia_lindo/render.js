const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
for(const k of ['titulo','horario']){const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/capas.html#'+k);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(700);
await p.screenshot({path:__dirname+'/capa_'+k+'.png',omitBackground:true});await p.close();}
await b.close();})();
