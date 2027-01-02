"use strict";
const assert = require("node:assert/strict");
const Polar = require("../assets/polar.js");
const sample = require("../assets/input.js").demo()[0];
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-9, a+" != "+b);

// Reference values from reset_model.load_reset on examples/R1.csv and R2.csv,
// before and after REchange_temp(100,400).
for (const [round,lower,upper,n,d,i,a] of [
  [1,0,580,7,25.520901084536558,48.61467983327171,2.2449870627048374],
  [2,0,580,7,30.52112003519573,49.614581641800704,2.2358950397980246],
  [1,100,400,4,25.359339449541356,47.50825608086985,1.924624979014565],
  [2,100,400,4,30.359669519041223,48.508222383768555,1.9096728172739958]
]) {
  const {svg,points,title,mean} = Polar.draw(sample,{lower,upper},round);
  assert.equal(title,round===1 ? "Equal area · NRM" : "Equal area · CoRM");
  assert.equal(points.length,n);
  assert.equal(mean.n,n);
  close(mean.dec,d);
  close(mean.inc,i);
  close(mean.alpha,a);
  assert.doesNotMatch(svg,/Star =|>Fisher mean<\/text>|<polygon(?! fill="gray")/);
  assert.match(svg,/<polygon fill="gray"/);
  assert.match(svg,/>Down<\/text>.*>Up<\/text>/);
  assert.ok(!/NaN|Infinity|undefined/.test(svg));
  for (const angle of [0,90,180,270]) assert.ok(svg.includes(">"+angle+"°<"));
}

const r1 = [{t:0,v:[1,0,0]}, {t:1,v:[1,0,-0.05]}, {t:2,v:[0,0,0]}];
const mixed = Polar.draw({r1},{lower:0,upper:2},1);
assert.deepEqual(mixed.points.map(p=>p.name),["Down","Up"]);
assert.match(mixed.svg,/cx="210" cy="75"/);
assert.doesNotMatch(mixed.svg,/Star =|>Fisher mean<\/text>|<polygon(?! fill="gray")/);
assert.equal(mixed.svg.split('<polygon fill="gray"').length-1,2);
const empty = Polar.draw({r1},{lower:2,upper:3},1);
assert.equal(empty.mean,null);
assert.deepEqual(empty.points,[]);
assert.doesNotMatch(empty.svg,/<polygon|<polyline|>Fisher mean</);
console.log("Equal-area projection, hemisphere and desktop Fisher comparisons passed");
