import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { chromium } from "playwright";

const server=spawn("python",["server.py","--port","0"],{stdio:["ignore","pipe","inherit"]});
let browser;
try {
  const [address]=await once(server.stdout,"data");
  const base=String(address).trim().replace("Worldforge: ","");
  browser=await chromium.launch({args:["--no-sandbox"]});
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  await page.goto(base+"/people");
  await page.getByRole("button",{name:"Veyla Thornroot",exact:true}).waitFor();
  await page.getByLabel("Directory view").selectOption("crossroads-company");
  assert.equal(await page.locator("#people-results button").count(),9);
  await page.getByRole("button",{name:"Veyla Thornroot",exact:true}).click();
  assert.match(await page.locator("#people-detail h2").textContent(),/Veyla/);
  assert.equal(await page.locator("#people-detail details[open]").count(),0);
  await page.locator("#people-detail summary").filter({hasText:"Appearance"}).click();
  await page.locator("#people-detail summary").filter({hasText:"Combat"}).click();
  assert.equal(await page.locator("#people-detail details[open]").count(),2);
  assert.equal(await page.locator("#people-detail meter").count(),2);
  await page.getByRole("button",{name:"Height comparison"}).click();
  assert.ok(await page.locator(".comparison").count()>=5);
  await page.getByRole("button",{name:"Relationship graph"}).click();
  assert.equal(await page.locator("canvas").count(),1);
  await page.getByLabel("Directory view").selectOption("");
  await page.getByLabel("Find a character").fill("Tazari");
  await page.getByRole("button",{name:"Tazari Moonstep",exact:true}).click();
  await page.locator("#people-detail summary").filter({hasText:"Historical combat"}).click();
  assert.match(await page.locator("#people-detail details[open]").textContent(), /historical reading/);
  assert.equal(await page.locator("#people-detail meter").count(),0);
  await page.getByLabel("Find a character").fill("Bren");
  await page.getByRole("button",{name:"Bren",exact:true}).click();
  await page.locator("#people-detail img").evaluate(image=>image.decode());
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
  const payload=await (await page.request.get(base+"/api/people")).text();
  assert.doesNotMatch(payload,/theron-ashvale|historical-blackscale|underbust|pending-veyla-thornroot/);
  assert.equal((await page.request.get(base+"/people-art/player-cards-theron-ashvale")).status(),404);
  assert.equal((await page.request.get(base+"/people-art/pending-veyla-thornroot")).status(),404);
  console.log("People directory desktop, mobile, artwork and disclosure checks passed");
} finally {
  if (browser) await browser.close();
  server.kill();
}
