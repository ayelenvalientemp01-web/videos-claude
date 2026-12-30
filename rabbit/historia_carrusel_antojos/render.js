const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
for(const [f,o] of [['historia.html','historia_carrusel_completa.png'],['historia_fondo.html','historia_carrusel_fondo.png']]){
await p.goto('file://'+__dirname+'/'+f);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(900);await p.screenshot({path:__dirname+'/'+o});}
await b.close();})();
