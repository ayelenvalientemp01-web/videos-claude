const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
for(const [hs,H,o] of [['',1350,'feliz_2027_post.png'],['#historia',1920,'feliz_2027_historia.png']]){
const p=await b.newPage({viewport:{width:1080,height:H}});await p.goto('file://'+__dirname+'/flyer.html'+hs);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1000);await p.screenshot({path:__dirname+'/'+o});await p.close();}
await b.close();})();
