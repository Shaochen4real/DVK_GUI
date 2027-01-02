// Run with Playwright and an installed Chromium browser.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
const input = require("../assets/input.js");
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.BROWSER_EXE});
  try {
    const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844}});
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("dialog",d=>d.accept());
    page.setDefaultTimeout(15000);
    await page.goto(pathToFileURL(path.join(__dirname,"../assets/index.html")).href);
    await page.waitForSelector("#workspace");
    await page.click("#open");
    for(const id of ["r1","r2"]) {
      const csv=fs.readFileSync(path.join(__dirname,"../../examples/"+id.toUpperCase()+".csv"),"utf8").trim();
      const sample=csv.split("\n").slice(1).join("\n");
      const content=[csv,sample.replaceAll("S01","S02"),sample.replaceAll("S01","Skip")].join("\n");
      await page.setInputFiles("#"+id,{name:id+".csv",mimeType:"text/csv",buffer:Buffer.from(content)});
    }
    await page.click("#load");
    await page.waitForFunction(()=>document.querySelector("#sample").length===3);
    await page.selectOption("#low","100"); await page.selectOption("#high","400");
    await page.click("#applyAll"); await page.click("#next");
    assert.equal(await page.innerText("#interval"),"100–400 °C");
    await page.click("#addRule");
    await page.selectOption(".rule select:first-child","R1mad_free");
    await page.fill(".rule input","3");
    assert.equal(await page.innerText("#matched"),"0 / 3 shown");
    await page.selectOption("#ruleView","Failed");
    assert.equal(await page.innerText("#matched"),"3 / 3 shown");
    await page.click("#search");
    await page.fill("#neighborsFilter","4");
    assert.equal(await page.locator("#candidates tbody tr").count(),3);
    await page.click("#closeSearch");
    await page.click("summary:text('Data and plot settings')");
    await page.click("#viewSource"); await page.waitForSelector("#raw tbody tr"); assert.equal(await page.locator("#raw tbody tr").count(),21);
    await page.click("#closeView");
    await page.click("#styleOpen");
    await page.locator("#styleFields summary").first().click();
    await page.locator('select[data-key="IZZImarker"]').selectOption("D");
    await page.click("#saveStyle");
    async function download(selector,name) {
      const [file]=await Promise.all([page.waitForEvent("download"),page.click(selector)]);
      if(process.env.EXPORT_DIR) await file.saveAs(path.join(process.env.EXPORT_DIR,name));
      return fs.readFileSync(await file.path());
    }
    const temperatures=await download("#tempExport","ranges.xlsx");
    await page.setInputFiles("#tempFile",{name:"ranges.xlsx",mimeType:"application/octet-stream",buffer:temperatures});
    await page.waitForFunction(()=>document.querySelector("#notice").textContent.includes("Applied 3"));
    for(const format of ["PNG","SVG","PDF","TIFF","JPEG"]) {
      await page.click("#figures");
      assert.equal(await page.inputValue("#imageFormat"),"PNG");
      assert.match(await page.innerText("#fileCount"),/^18 figures/);
      await page.locator(".checks").first().locator("input").nth(2).uncheck();
      if(format!=="PNG") {
        await page.locator("#choices button").last().click();
        await page.locator(".checks").last().locator("input").first().check();
      }
      await page.selectOption("#imageFormat",format);
      const bytes=await download("#saveFigures",format+".zip");
      const read=input.zipParts(bytes,128*1024*1024);
      const workbook=await read("Specimen Summary.xlsx");
      assert(workbook.length>1000);
      for(const id of ["S01","S02"]) {
        const file=(format==="PNG"?id+"/":"")+id+"_Rresetplot."+format.toLowerCase();
        assert((await read(file)).length>1000);
      }
      console.log(format,"OK",bytes.length);
    }
    for(const format of ["SVG","PNG","PDF","TIFF","JPEG"]) {
      await page.click("#figures");
      await page.locator("#choices button").nth(1).click();
      await page.locator(".checks").first().locator("input").first().check();
      await page.locator("#choices button").last().click();
      await page.locator(".checks").last().locator("input").last().check();
      assert.match(await page.innerText("#fileCount"),/^1 figure /);
      await page.selectOption("#imageFormat",format);
      const read=input.zipParts(await download("#saveFigures","combined-"+format+".zip"),128*1024*1024);
      const image=Buffer.from(await read("S01_Combined."+format.toLowerCase()));
      if(format==="SVG") {
        assert.equal((image.toString().match(/viewBox="0 0 420 370"/g)||[]).length,6);
        assert.match(image.toString(),/width="210mm" height="297mm"/);
        assert.deepEqual([...image.toString().matchAll(/>([A-F])<\/text>/g)].map(m=>m[1]),[..."ABCDEF"]);
        assert.doesNotMatch(image.toString(),/>R1zplot<\/text>|NaN|Infinity/);
        const svg=image.toString();
        for (const title of ["Zijderveld · NRM","Zijderveld · CoRM","Equal area · NRM","Equal area · CoRM"]) {
          assert.equal(svg.split(">"+title+"</text>").length-1,1);
        }
      } else if(format==="PNG") {
        assert.equal(image.readUInt32BE(16),2480);
        assert.equal(image.readUInt32BE(20),3508);
        assert.equal(image.readUInt32BE(image.indexOf("pHYs")+4),11811);
      } else if(format==="PDF") {
        assert.match(image.toString("latin1"),/\/MediaBox \[0 0 595\.27559\d* 841\.88976\d*\]/);
      } else if(format==="JPEG") {
        assert.equal(image.readUInt16BE(14),300);
        assert.equal(image.readUInt16BE(16),300);
      } else {
        assert.equal(image.readUInt32LE(18),2480);
        assert.equal(image.readUInt32LE(30),3508);
      }
      console.log("Combined",format,"OK",image.length);
    }
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
