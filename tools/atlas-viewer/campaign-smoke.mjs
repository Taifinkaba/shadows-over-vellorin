import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {readFileSync} from "node:fs";
import {chromium} from "playwright";

const checkpoint=JSON.parse(readFileSync(new URL("../../state/checkpoint.json", import.meta.url), "utf8"));
const server=spawn("python",["server.py","--port","0","--gm"]);
let browser;
try {
  const [[out],[privateLink]]=await Promise.all([once(server.stdout,"data"),once(server.stderr,"data")]);
  const base=String(out).trim().split(" ")[1];
  const token=String(privateLink).trim().split("#")[1];
  assert.ok(token);
  browser=await chromium.launch({args:["--no-sandbox"]});
  const page=await browser.newPage();
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  const get=path=>page.request.get(base+"/api/campaign?"+path);
  const privateTerms=/theron-ashvale|165647|155743|144887|Northern Veil|2619|Liora Fernwhisper|Vespara|emergency_reserve_cp|venom_policy/i;
  for (const q of ["action=home","action=search&q=theron-ashvale","action=record&id=duskiel",
                   "action=search&section=finances&gm=true","action=record&id=theron-ashvale","action=handoff"]) {
    assert.doesNotMatch(await (await get(q)).text(),privateTerms);
  }
  assert.equal((await get("action=panel&section=finances")).status(),404);
  await page.goto(base+"/campaign");
  await page.locator(".portraits img").first().waitFor();
  assert.doesNotMatch(await page.content(),privateTerms);
  await page.locator(".portraits button").first().click();
  await page.locator(".record").first().waitFor();
  assert.equal(await page.locator("details[open]").count(),0);
  await page.locator(".record summary").first().focus();
  await page.keyboard.press("Enter");
  assert.equal(await page.locator("details[open]").count(),1);
  await page.goto("about:blank");
  const homeResponse = page.waitForResponse(response => {
    const url = new URL(response.url());
    return url.pathname === "/api/campaign" && url.searchParams.get("action") === "home";
  });
  await page.goto(base+"/campaign#"+token);
  const {summary} = await (await homeResponse).json();
  await page.getByText("Open GPT handoff").waitFor();
  await page.locator(".hero .kicker").filter({hasText:/Annual Day [0-9]+/}).waitFor();
  assert.equal(new URL(page.url()).hash,"");
  await page.waitForFunction(()=>document.querySelector(".portraits img")?.naturalWidth>0);
  assert.ok(await page.locator(".portraits img").first().getAttribute("alt"));
  const panels=page.locator(".campaign-section");
  assert.equal(await panels.count(),18);
  assert.equal(await page.locator(".campaign-section[open]").count(),0);
  const environment=page.locator('[data-panel="environment"]');
  const wardrobe=page.locator('[data-panel="clothing"]');
  assert.equal(await environment.locator("dl").count(),0);
  await environment.locator("summary").focus();
  await page.keyboard.press("Space");
  await environment.getByText("Weather status",{exact:true}).waitFor();
  await wardrobe.locator("summary").click();
  await wardrobe.getByText("Status",{exact:true}).waitFor();
  assert.equal(await page.locator(".campaign-section[open]").count(),2);
  await environment.locator("summary").click();
  assert.equal(await wardrobe.getAttribute("open"),"");
  assert.ok(summary.environment.reference_season);
  const environmentLine = await page.locator(".environment-line").innerText();
  assert.ok(environmentLine.includes("Reference season · " + summary.environment.reference_season));
  assert.match(environmentLine, /Weather · Unestablished.*Temperature · Unknown/);
  if (checkpoint.theron.mp === null) {
    assert.match(await page.locator(".hero").innerText(), /MP\s+Unknown \/ [0-9,]+/);
  }
  const customAction = page.getByRole("button",{name:/Enter a custom action/});
  if (checkpoint.status === "ENDED") {
    assert.equal(await customAction.count(), 0);
  } else {
    await customAction.click();
    await page.getByRole("textbox",{name:"Draft action"}).fill("Ask about the next shelter.");
    assert.match(await page.locator("#action-draft").inputValue(),/Ask about the next shelter/);
  }
  assert.equal(await get("action=panel&section=environment").then(r=>r.status()),404);
  assert.equal((await get("action=culinary-index")).status(),404);
  assert.equal((await get("action=culinary-panel&section=festival-planning")).status(),404);
  const culinary=page.locator("[data-culinary-workspace]");
  assert.equal(await culinary.getAttribute("open"),null);
  await culinary.locator("summary").first().focus();
  await page.keyboard.press("Space");
  const culinaryPanels=culinary.locator(".campaign-section");
  await culinaryPanels.first().waitFor();
  assert.equal(await culinaryPanels.count(),12);
  assert.equal(await culinary.locator(".campaign-section[open]").count(),0);
  await culinary.getByText("Cooking profile",{exact:true}).click();
  await culinary.getByText("unknown",{exact:true}).first().waitFor();
  await culinary.getByText("Food preservation",{exact:true}).click();
  await culinary.getByText("Methods",{exact:true}).waitFor();
  assert.equal(await culinary.locator(".campaign-section[open]").count(),2);
  await culinary.getByRole("textbox",{name:"Exact recipe ID"}).fill("grilled-river-trout");
  await culinary.getByRole("button",{name:"Open recipe card"}).click();
  await culinary.getByText("Grilled river trout",{exact:true}).waitFor();
  await culinary.getByRole("button",{name:"Propose preparing a meal"}).click();
  assert.match(await page.locator("#action-draft").inputValue(),/grilled-river-trout/);
  assert.equal(await get("action=prepare-meal").then(r=>r.status()),404);

  await page.getByText("Open GPT handoff").click();
  assert.match(await page.locator("textarea").inputValue(),/END SESSION/);
  async function search(section,query) {
    await page.locator("#query").fill(query);
    await page.locator("#section").selectOption(section);
    await page.locator(".result").first().waitFor();
  }
  for (const section of ["characters","creatures","relationships","inventory","finances","properties",
      "businesses","magic","research","organizations","guilds","quests","travel","history","documentation"]) {
    await search(section,"");
    await page.locator(".result").first().click();
    await page.locator(".record summary").first().waitFor();
    await page.locator(".record summary").first().click();
  }
  await search("characters","veyla-thornroot");
  await page.locator(".result").first().click();
  await page.locator("h1").filter({hasText:"Veyla"}).waitFor();
  await page.locator("#filters summary").click();
  await page.locator("#field").selectOption("organization");
  await page.locator("#value").fill("crossroads-company");
  await page.locator("#query").fill("");
  await page.getByRole("button",{name:"Search",exact:true}).click();
  await page.locator(".result").first().waitFor();
  assert.equal(await page.locator(".result").count(),9);
  await page.locator("#query").fill("no-such-record-000");
  await page.locator("#query").press("Enter");
  await page.getByText(/No matching records/).waitFor();
  for(const width of [1440,768,360]){
    await page.setViewportSize({width,height:850});
    await page.locator("#home").click();
    await page.locator(".hero").waitFor();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await search("properties","chandlers-house");
    await page.locator(".result").first().click();
    await page.locator(".record summary").first().click();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await page.route("**/api/campaign?*", async route => {
    if (new URL(route.request().url()).searchParams.get("action") !== "home") return route.continue();
    const response = await route.fetch();
    const data = await response.json();
    data.summary.persona = "Synthetic display with a deliberately long campaign identity";
    data.summary.character.mp = 999999999999;
    data.summary.environment.environmental_warnings = ["Synthetic travel warning"];
    data.summary.environment.meteorological_season = {name:"winter"};
    await route.fulfill({response, json:data});
  });
  await page.locator("#home").click();
  await page.getByText("Synthetic travel warning").waitFor();
  assert.match(await page.locator(".environment-line").innerText(),/Local season · Winter/);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.unrouteAll();
  for(const link of ["/","/people"]) assert.equal((await page.request.get(base+link)).status(),200);
  await page.goto(base+"/campaign#invalid");
  await page.reload();
  await page.getByText(/Unable to open/).waitFor();
  assert.deepEqual(errors,[]);
  console.log("Campaign Chromium checks passed");
} finally {
  await browser?.close();
  server.kill();
}
