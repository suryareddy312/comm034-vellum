const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert')
;(async()=>{
 const base=process.argv[2]||'http://127.0.0.1:5058', dir=process.argv[3]||'build'
 fs.mkdirSync(dir,{recursive:true})
 const exe=process.env.BROWSER_PATH
 const browser=await chromium.launch({executablePath:exe,headless:true})
 try{
 const page=await browser.newPage({viewport:{width:1360,height:910}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('response',r=>{if(r.status()>=400)console.error(r.status(),r.url())})
 const shot=async name=>{await page.screenshot({path:path.join(dir,name+'.png'),fullPage:true});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow '+name)}
 page.setDefaultTimeout(90000)
 await page.goto(base+'/')
 await shot('desk')
 await page.click('#sample')
 await page.click('#action')
 await page.waitForSelector('#matrix article')
 assert.equal(await page.locator('#matrix article').count(),3)
 await shot('comparison')
 await page.click('#back')
 await page.click('#action')
 await page.waitForSelector('#matrix article')
 assert.equal(await page.locator('.statusline').allTextContents().then(ls=>ls.join(',')),'Cache hit,Cache hit,Cache hit')
 await shot('repeat')
 await page.goto(base+'/collection')
 if(process.argv[4]==='publish'){
   await Promise.all([page.waitForNavigation(),page.click('#publish')])
 }
 await shot('collection')
 await page.setViewportSize({width:390,height:844})
 await shot('phone-report')
 await page.goto(base+'/')
 await shot('phone')
 await page.setInputFiles('#draft',[{name:'draft.txt',mimeType:'text/plain',buffer:Buffer.from('Clay slips. Clay turns.')},{name:'copy.txt',mimeType:'text/plain',buffer:Buffer.from('Clay slips. Clay turns.')}])
 await page.uncheck('[value=openings]')
 await page.click('#action')
 await page.waitForSelector('#matrix article')
 assert.equal(await page.locator('#matrix article').count(),2)
 assert((await page.locator('#matrix').textContent()).includes('Duplicate in batch'))
 assert(!(await page.locator('#matrix').textContent()).includes('Sentence openings'))
 await shot('phone-results')
 assert.deepEqual(errors,[])
 console.log('OK desktop, mobile, sample, upload, duplicate, repeat, projection, collection')
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
