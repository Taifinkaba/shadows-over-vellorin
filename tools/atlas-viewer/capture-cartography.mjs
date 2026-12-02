import { spawn } from "node:child_process";
import { existsSync, mkdirSync } from "node:fs";
import { once } from "node:events";
import { chromium } from "playwright";

const server=spawn("python",["server.py","--port","0"],{stdio:["ignore","pipe","inherit"]});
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
  for (const width of [360,600,1024,1920]) {
    const page=await browser.newPage({viewport:{width,height:width<700?870:1030},deviceScaleFactor:1});
    await page.goto(base);
    await page.waitForFunction(()=>document.querySelector("#checkpoint").textContent.includes("23:58"));
    const folder=`../../maps/generated/cartography/v1.0/viewer/${width}`;
    mkdirSync(folder,{recursive:true});
    for(const [name,id] of [
      ["royal","vellorin"],["ashvale","vellorin"],["estate","therons-commercial-estate"],
      ["dsi-academy","dsi-academy"],["worldroot","worldroot"],["eternal-barrier","eternal-barrier"],
    ]){
      const ready=page.waitForResponse(response=>response.url().includes("/api/scene")&&response.ok());
      if(name==="ashvale")await page.locator("#ashvale-inset").click();
      else await page.locator("#map-select").selectOption(id);
      await ready;
      await page.waitForFunction(id=>document.querySelector("#map").dataset.labelMap===id,id);
      const checks=await page.evaluate(()=>{
        const items=[...document.querySelectorAll(".atlas-map-label")];
        const boxes=items.map(node=>node.getBoundingClientRect());
        const overlaps=boxes.reduce((total,a,i)=>total+boxes.slice(i+1).filter(b=>
          a.left<b.right && b.left<a.right && a.top<b.bottom && b.top<a.bottom).length,0);
        return {labels:items.length,overlaps,overflow:document.documentElement.scrollWidth>innerWidth};
      });
      if(checks.overflow || checks.overlaps)throw new Error(`${width} ${name}: ${JSON.stringify(checks)}`);
      console.log(width,name,JSON.stringify(checks));
      await page.evaluate(()=>{ document.activeElement?.blur(); window.scrollTo(0,0); });
      await page.screenshot({animations:"disabled",path:`${folder}/${name}.png`});
    }
    await page.close();
  }
} finally {
  await browser?.close();
  server.kill();
}
