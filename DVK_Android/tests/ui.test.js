/* Run with Node.js, Playwright and Chromium. Set BROWSER_EXE to use installed Edge. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
(async () => {
  const browser = await chromium.launch({executablePath:process.env.BROWSER_EXE});
  try {
    const page = await browser.newPage({isMobile:true,hasTouch:true});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("console",m=>{ if(m.type()==="error") errors.push(m.text()); });
    await page.addInitScript(() => { let parts=[];
      window.Android={save:(name,mime,b64,last)=>{
        parts.push(atob(b64));
        if(last) { window.saved=[name,mime,parts.join(""),parts.length]; parts=[]; }
        return true;
      }}; });
    await page.goto(pathToFileURL(path.join(__dirname,"../assets/index.html")).href);
    await page.waitForSelector("#workspace");
    assert.deepEqual(errors,[]);
    assert.equal(await page.textContent("#name"),"S01");
    assert.equal(await page.textContent("header strong"),"DVK");
    assert.equal(await page.getAttribute("html","lang"),"en");
    for (const [width,height] of [[320,568],[390,844],[844,390],[600,960],[768,1024],[1280,800]]) {
      await page.setViewportSize({width,height});
      const check=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"page overflow at "+width);
      await check();
      const cols=await page.evaluate(()=>document.querySelector("aside").offsetLeft<document.querySelector("#overview").offsetLeft);
      assert.equal(cols,width>=680);
      const charts=page.locator("#chartPanel img");
      assert.equal(await charts.count(),6);
      assert.equal(await page.locator("#chartPanel section > p:visible").count(),0);
      assert.equal(await page.locator('#chartPanel .sr-only[id$="-legend"]').count(),6);
      await charts.evaluateAll(images=>Promise.all(images.map(img=>img.decode())));
      const positions=await charts.evaluateAll(images=>images.map(img=>img.getBoundingClientRect().left));
      assert.equal(positions[1]>positions[0],width>=680);
      assert.equal(positions[2],positions[0]);
      assert.deepEqual(await page.locator("#chartPanel section").evaluateAll(cards=>cards.map(c=>c.id)),
        ["plot-reset","plot-mt","plot-r1-zij","plot-r2-zij","plot-r1-polar","plot-r2-polar"]);
      if (process.env.SHOTS) await page.screenshot({path:path.join(process.env.SHOTS,width+".png"),fullPage:true});
      if (width>=680) {
        await page.click("#plot-reset .expand");
        assert((await charts.first().boundingBox()).width>(await charts.nth(1).boundingBox()).width);
        await page.click("#plot-reset .expand");
      }
      await page.click("#open"); await check(); await page.click("#open");
      await page.click("#search"); await check(); await page.click("#closeSearch");
      await page.evaluate(()=>window.scrollTo(0,0));
      console.log("layout",width,height);
    }
    await page.setViewportSize({width:390,height:844});
    await page.click("#open");
    assert.equal(await page.locator(".picker span").first().textContent(),"Choose file");
    await page.click("#load");
    assert.equal(await page.textContent("#notice"),"Choose a file for each measurement round.");
    for(const round of ["R1","R2"]) await page.setInputFiles("#"+round.toLowerCase(),path.join(__dirname,"../../examples/"+round+".csv"));
    assert.equal(await page.locator(".picker span").first().textContent(),"R1.csv");
    await page.click("#load");
    await page.waitForSelector("#import",{state:"hidden"});
    assert.equal(await page.textContent("#source"),"Imported");
    await page.selectOption("#low","100"); await page.selectOption("#high","400");
    await page.click("#range button"); await page.reload(); await page.waitForSelector("#workspace");
    assert.equal(await page.textContent("#interval"),"100–400 °C");
    for(const mode of ["reset","mt","r1-zij","r2-zij","r1-polar","r2-polar"]) {
      const card=page.locator("#plot-"+mode);
      await card.locator("summary").click();
      await card.locator("tbody tr").first().waitFor();
      if(mode.endsWith("-polar")) assert.match(await card.locator("details p").innerText(),/Fisher mean.*α95/);
      await card.locator("summary").click();
      await card.locator(".savePlot").click();
      assert.equal(await page.evaluate(()=>saved[0]),"DVK-"+mode+".svg");
      assert.match(await page.evaluate(()=>saved[2]),/<svg/);
      if(mode.endsWith("-polar")) {
        const svg=await page.evaluate(()=>saved[2]);
        assert.match(svg,/>Down<\/text>.*>Up<\/text>/);
        assert.doesNotMatch(svg,/>Fisher mean<\/text>|<polygon(?! fill="gray")/);
      }
    }
    await page.fill("#minN","3");
    await page.click("#saveProject");
    await page.waitForFunction(()=>saved[0].endsWith(".dvk"));
    const project=Buffer.from(await page.evaluate(()=>btoa(saved[2])),"base64");
    assert.equal(project.subarray(0,2).toString(),"PK");
    await page.fill("#minN","");
    await page.selectOption("#low","0");
    await page.click("#range button");
    page.once("dialog",d=>d.accept());
    await page.setInputFiles("#openProject",{name:"roundtrip.dvk",mimeType:"application/zip",buffer:project});
    await page.waitForFunction(()=>document.querySelector("#interval").textContent==="100–400 °C");
    assert.equal(await page.inputValue("#minN"),"3");
    await page.reload(); await page.waitForSelector("#workspace");
    assert.equal(await page.textContent("#interval"),"100–400 °C");
    assert.equal(await page.inputValue("#minN"),"3");
    assert(await page.isEnabled("#saveProject"));
    await page.click("#search");
    assert.equal(await page.locator("#candidates tbody tr").count(),15);
    if (process.env.SHOTS) await page.locator("#heatmap").screenshot({path:path.join(process.env.SHOTS,"heatmap.png")});
    const initialMetric=await page.inputValue("#mapMetric");
    await page.selectOption("#mapMetric",{index:1});
    assert.notEqual(await page.inputValue("#mapMetric"),initialMetric);
    await page.click("#saveMap");
    assert.equal(await page.evaluate(()=>saved[1]),"image/svg+xml");
    const cells=page.locator("#heatmap rect[data-cell]");
    assert.equal(await cells.count(),15);
    await cells.first().click();
    const applied=await page.textContent("#interval");
    await cells.last().click();
    assert.notEqual(await page.textContent("#interval"),applied);
    await page.click("#saveWindows");
    assert.match(await page.evaluate(()=>saved[2]),/max_delta_B_uT/);
    const first=page.locator("#candidates button").first();
    const range=await first.textContent();
    await first.click();
    assert.equal(await page.textContent("#interval"),range+" °C");
    await page.fill("#minN","99");
    assert(await page.isDisabled("#export"));
    await page.fill("#minN","");
    await page.click("#export");
    assert.match(await page.evaluate(()=>saved[2]),/B_RESET_uT/);
    // Pad a valid CSV to exercise multi-chunk binary transfer and reopen it.
    page.once("dialog",d=>d.accept());
    await page.click("#open");
    for (const round of ["R1","R2"]) {
      const csv=require("node:fs").readFileSync(path.join(__dirname,"../../examples/"+round+".csv"));
      await page.setInputFiles("#"+round.toLowerCase(),{name:round+".csv",mimeType:"text/csv",
        buffer:Buffer.concat([csv,Buffer.alloc(120000,32)])});
    }
    await page.click("#load");
    await page.waitForSelector("#import",{state:"hidden"});
    await page.click("#saveProject");
    await page.waitForFunction(()=>saved[0].endsWith(".dvk") && saved[3]>1);
    assert.equal(await page.evaluate(async()=>{
      const bytes=Uint8Array.from(saved[2],c=>c.charCodeAt(0));
      return (await Projects.open(new File([bytes],"large.dvk"))).samples[0].name;
    }),"S01");
    assert.deepEqual(errors,[]);
    console.log("import, fit, .dvk round trip, persistence, six plots, search, filtering and bridge payloads passed");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
