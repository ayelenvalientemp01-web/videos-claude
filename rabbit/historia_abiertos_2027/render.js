const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/historia.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(900);
await p.screenshot({path:__dirname+'/historia_abiertos_2027.png'});await b.close();})();
