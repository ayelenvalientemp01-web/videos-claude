const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1080}});
await p.goto('file://'+__dirname+'/logo.html');await p.waitForTimeout(400);
await p.screenshot({path:__dirname+'/'+(process.argv[2]||'rabbit_logo_navidad.png')});await b.close();})();
