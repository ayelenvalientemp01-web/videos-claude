const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
for(const [f,o] of [['historia.html','historia_abiertos_2027_frente.png'],['historia_picada.html','historia_abiertos_2027_picada.png']]){
await p.goto('file://'+__dirname+'/'+f);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(900);await p.screenshot({path:__dirname+'/'+o});}
await b.close();})();
