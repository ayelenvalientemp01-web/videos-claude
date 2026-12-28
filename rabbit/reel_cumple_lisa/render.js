// node render.js [fps] [segundos] [carpeta] — saca cada cuadro llamando a setT(t)
const {chromium}=require('playwright');const fs=require('fs');
const FPS=+(process.argv[2]||30),DUR=+(process.argv[3]||28.5),OUT=process.argv[4]||__dirname+'/_cuadros';
(async()=>{fs.mkdirSync(OUT,{recursive:true});const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/reel.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(800);
const only=process.argv[5]?process.argv[5].split(',').map(Number):null;
const n=Math.round(FPS*DUR);for(let i=0;i<n;i++){const t=i/FPS;if(only&&!only.some(x=>Math.abs(x-t)<.5/FPS))continue;
 await p.evaluate(t=>setT(t),t);await p.screenshot({path:`${OUT}/f${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93});}
await b.close();})();
