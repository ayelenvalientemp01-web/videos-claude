const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1400}});
await p.goto('file://'+__dirname+'/flyers.html');await p.waitForLoadState('networkidle');await p.evaluate(()=>document.fonts.ready);
for(const i of [1,2,3,4]) await p.locator('#f'+i).screenshot({path:__dirname+`/flyer_${i}.png`});await b.close()})();
