"use strict";
const test=require("node:test"), assert=require("node:assert/strict");
const input=require("../assets/input.js"), projects=require("../assets/project.js");
const data=()=>({samples:input.demo(),index:0,ranges:[[100,400]],filters:["S","3","0.2","0.4"],demo:true});

test("demo can be saved, reopened and saved again without local paths",async()=>{
  const bytes=await projects.encode(data());
  const opened=await projects.open(new File([bytes],"analysis.dvk"));
  assert.deepEqual(opened.samples,data().samples);
  assert.deepEqual(opened.filters,data().filters);
  assert.deepEqual(opened.ranges,data().ranges);
  assert.deepEqual(await projects.encode(JSON.parse(JSON.stringify(opened))),bytes);
});
test("TSV inputs are made portable for the desktop CSV reader",async()=>{
  const files=input.demoText().map((s,i)=>new File([s.replaceAll(",","\t")],"R"+i+".tsv"));
  const sources=await projects.capture([...files,undefined]);
  assert.match(sources.r1.name,/\.csv$/);
  const bytes=await projects.encode({...data(),demo:false,sources});
  assert.deepEqual((await projects.open(new File([bytes],"analysis.dvk"))).samples,data().samples);
});
test("reject corrupted archives and missing original inputs",async()=>{
  const bytes=await projects.encode(data());
  bytes[50]^=1;
  await assert.rejects(projects.open(new File([bytes],"broken.dvk")),/Checksum/);
  await assert.rejects(projects.encode({...data(),demo:false}),/Reimport/);
});
