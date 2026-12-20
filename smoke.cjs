// Run the built UI in an isolated browser with fixture data and no external requests.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const {chromium} = require('playwright')
const root = path.resolve('dist')
async function check(){
 const browser = await chromium.launch({channel:'msedge',headless:true})
 try{
 const page = await browser.newPage({serviceWorkers:'block'})
 page.setDefaultTimeout(8000)
 const errors=[]
 page.on('pageerror', e=>errors.push(e.message))
 const start=Date.now()-5000
 const run={id:41,status:'done',start,end:start+4000,task:'Deneme',commands:[],events:[[start,'system','Başladı','fleet'],[start+4000,'done','Bitti','fleet']],result:'Tamam'}
 run.lanes=['lead','1','2'].map((lane,i)=>({lane,role:'Rol '+i,task:'Test',status:'done',commands:[{code:0,command:'test'}],start,end:start+3000,result:'Rapor'}))
 await page.addInitScript(snapshot=>{window.EventSource=class {constructor(){setTimeout(()=>this.onmessage({data:JSON.stringify(snapshot)}),50)} close(){}}},{runs:[run],model:'fixture',key:'offline'})
 await page.route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.origin!=='http://localhost:9999')return route.abort()
  const file=path.resolve(root,'.'+(url.pathname==='/'?'/index.html':url.pathname))
  if(!file.startsWith(root+path.sep)||!fs.existsSync(file))return route.abort()
  return route.fulfill({path:file})
 })
 await page.goto('http://localhost:9999/')
 await page.waitForSelector('.team')
 assert.equal(await page.locator('.branch').count(),2)
 assert.equal(await page.locator('.feed button').count(),3)
 await page.click('header .primary')
 await page.waitForSelector('dialog textarea')
 await page.keyboard.press('Escape')
 for(const width of [390,1440]){
  await page.setViewportSize({width,height:900})
  assert.equal(await page.evaluate(()=>document.body.scrollWidth),width)
 }
 assert.deepEqual(errors,[])
 console.log('Geçti · 2 alt ajan, 3 kart, görev penceresi, mobil ve masaüstü')
 }finally{await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1})
