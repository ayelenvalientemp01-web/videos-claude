const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:5400,height:1350}});
await p.goto('file://'+__dirname+'/carrusel.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1200);
await p.screenshot({path:__dirname+'/_completo.png'});
for(let i=0;i<5;i++)await p.screenshot({path:`${__dirname}/carrusel_antojos_${i+1}.png`,clip:{x:i*1080,y:0,width:1080,height:1350}});
await b.close();})();
