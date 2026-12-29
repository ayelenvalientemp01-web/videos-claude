// node render.js -> flyer estático (último instante) + cuadros del video
const {chromium}=require('playwright');const fs=require('fs');
const FPS=30,DUR=+(process.argv[2]||9),OUT=__dirname+'/_cuadros';
(async()=>{fs.mkdirSync(OUT,{recursive:true});const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/flyer.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800);
await p.evaluate(async()=>await setT(11.6));await p.screenshot({path:__dirname+'/flyer_lluvia_abiertos_delivery.png'});
if(process.argv[3]!=='solo'){for(let i=0;i<FPS*DUR;i++){await p.evaluate(async t=>await setT(t),i/FPS);await p.screenshot({path:`${OUT}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93});}}
await b.close();})();
