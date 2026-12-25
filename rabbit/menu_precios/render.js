const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
for(const k of ['comer','tomar']){const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/menu.html#'+k);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(900);
await p.screenshot({path:__dirname+'/menu_para_'+k+'.png'});await p.close();}
await b.close();})();
