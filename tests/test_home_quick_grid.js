const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch(process.platform==='win32'?{channel:'msedge'}:{});
 try{
 for(const file of ['zh-CN/dashboard_demo.zh-CN.html','zh-TW/dashboard_demo.zh-TW.html','dashboard_demo.html']){
  const page=await browser.newPage({viewport:{width:375,height:812}});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.setDefaultTimeout(3500);
  await page.goto(pathToFileURL(path.resolve(__dirname,'..',file)).href);
  const tile=id=>page.locator('#homeQuickStrip [data-source="'+id+'"]');
  const dialog=page.locator('#quickCard');
  const values=()=>page.locator('#quickChoices button');
  const toggle=async id=>{
    const input=tile(id).locator('input');
    const before=await input.isChecked();
    await tile(id).locator('label').click();
    await page.waitForFunction(([id,want])=>{
      const source=document.getElementById(id);
      const home=document.querySelector('[data-source="'+id+'"] input');
      return !home.disabled&&source.checked===want&&home.checked===want;
    },[id,!before]);
  };
  await page.waitForSelector('#homeQuickStrip input:enabled',{state:'attached'});
  const order=await page.locator('#homeQuickStrip > div').evaluateAll(nodes=>nodes.map(el=>el.dataset.source||el.id));
  assert.deepEqual(order,['preheatToggle','lightingBrake','autoShift_enabled','lightingHighStrobe','lightingRearFog','reverseRearFog','doorHzEnabled','summonRangeToggle','serviceQuickTile']);
  assert.equal(await page.locator('#homeS3xy,#nagQuickTile').count(),0);
  assert.equal(await page.locator('#homeMetrics > .metric:not(.visuallyHidden)').count(),2);
  const requests=()=>page.evaluate(()=>window.__t2DemoRequests.filter(r=>r.path==='/api/service-mode/enter').length);
  await page.click('#homeServiceEnter');
  await page.click('#quickCancel');
  assert.equal(await requests(),0);
  await page.click('#homeServiceEnter');
  await page.click('#quickConfirm');
  await page.waitForSelector('#quickConfirm',{state:'hidden'});
  assert.equal(await requests(),1);
  assert.equal(await page.locator('#quickChoices').innerText(),await page.locator('#serviceSettingsStatus').textContent());
  await page.click('#quickCancel');
  await toggle('preheatToggle');
  assert.equal(await dialog.isVisible(),false);
  await tile('preheatToggle').locator('label').click();
  await page.click('#quickCancel');
  assert.equal(await page.isChecked('#preheatToggle'),false);
  await tile('preheatToggle').locator('label').click();
  await values().nth(3).click();
  await page.click('#quickConfirm');
  await page.waitForFunction(()=>document.querySelector('#preheatToggle').checked&&Number(document.querySelector('#preheatTargetC').value)===35);
  for(const [id,source] of [['lightingHighStrobe','lightingHighSec'],['lightingRearFog','lightingFogSec']]){
    await tile(id).locator('button').click({position:{x:40,y:20}});
    await values().last().click();
    await page.click('#quickConfirm');
    await page.waitForFunction(id=>{const el=document.getElementById(id);return !el.disabled&&el.selectedIndex===el.options.length-1},source);
    assert.equal(await page.isChecked('#'+id),false);
  }
  const brake=tile('lightingBrake');
  const brakeWrites=()=>page.evaluate(()=>window.__t2DemoRequests.filter(r=>r.path==='/api/lighting/update'&&r.query.includes('dynamicBrakeMode')).length);
  const checkBrake=async mode=>{
    await page.waitForFunction(mode=>{
      const source=document.getElementById('lightingBrake');
      const home=document.querySelector('[data-source="lightingBrake"]');
      return !source.disabled&&source.value===mode&&home.querySelector('input').checked===(mode!=='0')&&
        home.querySelector('button').hidden===(mode==='0')&&
        home.querySelector('.qs').textContent.startsWith(source.selectedOptions[0].textContent);
    },mode);
    assert.equal(await dialog.isVisible(),false);
  };
  const tapBrake=()=>brake.click({position:{x:40,y:20}});
  await checkBrake('0');
  await tapBrake();
  assert.equal(await brakeWrites(),0);
  for(const [target,mode] of [['switch','1'],['card','2'],['card','1'],['card','2'],['switch','0']]){
    if(target==='card')await tapBrake();
    else await brake.locator('label').click();
    await checkBrake(mode);
  }
  await tapBrake();
  assert.equal(await brakeWrites(),5);
  await page.reload();
  await checkBrake('0');
  await brake.locator('label').click();
  await checkBrake('2');
  for(const id of order.slice(2,8)){
    console.log(file,id);
    await toggle(id);
    assert.equal(await dialog.isVisible(),false);
  }
  assert.deepEqual(errors,[]);
  await page.close();
 }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
