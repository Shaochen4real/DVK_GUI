"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const sample=require("../assets/input.js").demo()[0];
const engine=require("../assets/engine.js");
require("../assets/heatmap.js");
const steps=engine.steps(sample),windows=engine.search(sample);
test("Desktop temperature map axes, metrics, valid cells and selected range",()=>{
  for (const key of ["drift","field","sigma","beta","frac","q","neighbors"]) {
    const svg=Heatmap.plot("A & B <1>",steps,windows,windows[0],key);
    assert.match(svg,/A &amp; B &lt;1&gt;/);
    assert.match(svg,/Lower temperature \(°C\)/);
    assert.match(svg,/Upper temperature \(°C\)/);
    assert.equal(svg.match(/data-cell=/g).length,15);
    assert.equal(svg.match(/aria-pressed="true"/g).length,1);
    assert.doesNotMatch(svg,/NaN|Infinity|undefined/);
  }
});
test("A single isolated range has no drift but remains selectable",()=>{
  const single=[{lower:0,upper:200,drift:null,neighbors:0}];
  const svg=Heatmap.plot("S",steps.slice(0,3),single,single[0],"drift");
  assert.match(svg,/No values for this metric/);
  assert.match(svg,/data-cell="0"/);
  assert.match(svg,/x="66" y="49" width="100" height="100"/);
  assert.doesNotMatch(Heatmap.plot("S",steps.slice(0,3),single,null,"neighbors"),/NaN|Infinity/);
});
