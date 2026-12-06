import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { once } from "node:events";
import { chromium } from "playwright";

const server=spawn("python",["server.py","--port","0"],{stdio:["ignore","pipe","inherit"]});
const checkpoint = JSON.parse(readFileSync(new URL("../../state/checkpoint.json", import.meta.url), "utf8"));
let browser;
try {
  const [address]=await Promise.race([
    once(server.stdout,"data"),
    once(server,"exit").then(([code])=>{throw new Error(`Server exited with code ${code}`);}),
  ]);
  const base=String(address).trim().replace("Worldforge: ","");
  browser=await chromium.launch({
    executablePath:process.env.CHROMIUM_PATH || (existsSync("/usr/bin/chromium") ? "/usr/bin/chromium" : undefined),
    args:["--no-sandbox"],
  });
  const page=await browser.newPage({viewport:{width:1440,height:900},acceptDownloads:true});
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.goto(base);
  await page.waitForFunction(time=>document.querySelector("#checkpoint").textContent.includes(time), checkpoint.time);
  assert.ok((await page.locator("#checkpoint").textContent()).includes(checkpoint.location));
  assert.equal(await page.locator("#draft").isChecked(),false);
  await page.locator("#theme").selectOption("sovereign");
  await page.waitForFunction(()=>getComputedStyle(document.querySelector("#map")).backgroundColor==="rgb(181, 202, 212)");
  await page.locator("#theme").selectOption("");
  await page.locator("#ashvale-inset").click();
  await page.waitForFunction(()=>document.querySelector('[data-feature="eastrun"]'));
  await page.locator("#search").fill("Caelthorne");
  await page.locator("#results button").filter({hasText:"Caelthorne"}).first().click();
  assert.match(await page.locator("#detail").textContent(),/524, 401/);
  await page.locator("#edition").selectOption("v2");
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("v2 ·"));
  await page.locator("#draft").check();
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("1000 m per unit"));
  await page.locator("#results button").filter({hasText:"Caelthorne"}).first().click();
  assert.match(await page.locator("#detail").textContent(),/524, 401/);
  const axis=await page.evaluate(async()=>{
    const {toLeaflet}=await import("/app.js");
    return [toLeaflet([0,0],850),toLeaflet([1200,850],850),toLeaflet([8,9,12],850,true)];
  });
  assert.deepEqual(axis,[[850,0],[0,1200],[12,8]]);
  const before=await page.locator(".leaflet-atlas-politics-pane path").count();
  await page.locator("#layer-proposed").uncheck();
  assert.ok(await page.locator(".leaflet-atlas-politics-pane path").count()<before);
  await page.locator("#layer-proposed").check();
  await page.locator("#edition").selectOption("v1");
  await page.waitForFunction(()=>!Array.from(document.querySelector("#map-select").options).some(o=>o.value==="tiravel"));
  await page.locator("#edition").selectOption("current");
  await page.waitForFunction(()=>Array.from(document.querySelector("#map-select").options).some(o=>o.value==="tiravel"));
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("v2.1"));
  await page.locator("#edition").selectOption("v2");
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("v2 ·"));
  await page.locator("#edition").selectOption("current");
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("v2.1"));
  await page.locator("#map-select").selectOption("aetherion-grand-transit-city");
  assert.match(await page.locator("#notice").textContent(),/unplaced map/);
  assert.match(await page.locator("#annotations").textContent(),/Unassigned gateway record 7/);
  await page.locator("#discovery-filter").selectOption("visited");
  await page.locator("#search").fill("Tiravel");
  await page.locator("#results button").filter({hasText:"Tiravel"}).first().click();
  assert.match(await page.locator("#detail").textContent(),/historically-visited/);
  await page.locator("#discovery-filter").selectOption("all");
  await page.locator("#map-select").selectOption("tiravel");
  assert.match(await page.locator("#breadcrumb").textContent(),/Tiravel island/);
  await page.locator("#map-select").selectOption("dsi-academy");
  assert.match(await page.locator("#breadcrumb").textContent(),/VellorinGreyhaven ValleyDSI Academy/);
  await page.locator("#map-select").selectOption("vellorin");
  await page.getByText("Plan a route",{exact:true}).click();
  await page.locator("#origin").fill("ashvale-estate");
  await page.locator("#destination").fill("eastrun");
  await page.locator("#measure").click();
  await page.waitForFunction(()=>document.querySelector("#route-result").textContent.includes("straight line"));
  await page.locator("#draft").uncheck();
  await page.locator("#planning").check();
  await page.locator("#route").click();
  await page.waitForFunction(()=>document.querySelector("#route-result").textContent.includes("ashvale-estate"));
  await page.locator("#edition").selectOption("historical");
  await page.locator("#map-select").selectOption("iv");
  await page.waitForFunction(()=>document.querySelector("#historical").naturalWidth>0);
  await page.locator("#edition").selectOption("current");
  await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("v2.1"));
  await page.getByText("Design review",{exact:true}).click();
  await page.locator("#group").selectOption("celestial");
  await page.locator("#inspect-group").click();
  await page.waitForFunction(()=>document.querySelector("#map-select").value==="celestial-frontier");
  assert.match(await page.locator("#annotations").textContent(),/Unmaking Presence/);
  assert.equal(await page.locator("#approval").isDisabled(),true);
  assert.equal(await page.locator("#group option").filter({hasText:"approved"}).count(),10);
  assert.match(await page.locator("#approval-revision").textContent(),/f15cce35d58ef0420934a45cb90047b58c1682f7077dfe561fe5e88ffd2dc50e/);
  const [feedback]=await Promise.all([page.waitForEvent("download"),page.locator("#defer").click()]);
  assert.equal(feedback.suggestedFilename(),"worldforge-review-feedback.json");
  const [atlas]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);
  assert.equal(atlas.suggestedFilename(),"worldforge-player.json");
  const safe=await (await page.request.get(`${base}/api/atlas?draft=1`)).json();
  assert.ok(Object.values(safe.features).every(f=>f.properties.visibility==="player"));
  assert.equal((await page.request.get(`${base}/maps/catalog.json`)).status(),404);
  assert.deepEqual(errors,[]);
  if(process.env.ATLAS_SCREENSHOT) await page.screenshot({path:process.env.ATLAS_SCREENSHOT,fullPage:true});
  console.log("Chromium atlas smoke checks passed");
}finally{
  await browser?.close();
  server.kill();
}
