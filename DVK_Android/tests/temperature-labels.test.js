"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const labels=require("../assets/temperature-labels.js");
const zij=require("../assets/zij.js");
require("../assets/mainplots.js");

test("select the stronger component independently in each round",()=>{
  const temps=[0,100,150,200,250,275,300,325,350,375,412.5];
  const rows=temps.map((t,i)=>({t,v:[-.04,.03,2.5-.2*i]}));
  const sample={r1:rows,r2:rows.map(({t,v})=>({t,v:[v[0],-v[2],v[1]]}))};
  for(const round of [1,2]) {
    const {svg}=zij.draw(sample,{lower:150,upper:325},round);
    assert.ok(svg.includes('data-projection="'+(round===1?"UP":"N")+'"'));
    const steps=[...svg.matchAll(/data-step="([^"]+)"/g)].map(m=>Number(m[1]));
    assert.deepEqual(steps.slice(0,2),[0,412.5]);
    assert.match(svg,/>NRM<\/text>/);
    assert.match(svg,/>412\.5<\/text>/);
    assert.ok(steps.length>2 && steps.length<temps.length);
    assert.ok(steps.every(t=>temps.includes(t)));
    assert.equal(new Set(steps).size,steps.length);
  }
});

test("RESET labels clear symbols, curve segments, fit and other labels",()=>{
  const rows=[0,100,150,200,225,250,275,300,350,400].map((t,i)=>({
    t,x:[0,.02,.05,.085,.11,.19,.31,.44,.49,.55][i],y:1-i*.075
  }));
  const {svg}=MainPlots.draw({r1:rows,r2:rows},{lower:100,upper:400,intercept:1,slope:-1},"reset");
  const segments=[];
  for(const match of svg.matchAll(/points="([^"]+)"/g)) {
    const points=match[1].split(" ").map(pair=>pair.split(",").map(Number));
    for(let i=1;i<points.length;i++) segments.push([points[i-1],points[i],1]);
  }
  for(const match of svg.matchAll(/circle cx="([^"]+)" cy="([^"]+)" r="([^"]+)"/g)) {
    const p=[+match[1],+match[2]];
    segments.push([p,p,+match[3]]);
  }
  const size=+svg.match(/data-projection="RESET"[^>]*font-size="([^"]+)"/)[1];
  const boxes=[];
  for(const [,t,x,y] of svg.matchAll(/data-step="([^"]+)" x="([^"]+)" y="([^"]+)"/g)) {
    const w=labels.width(t,size)/2;
    const box=[+x-w,+y-size*.85,+x+w,+y+size*.2];
    assert.ok(!segments.some(segment=>labels.hits(box,segment)),t);
    assert.ok(!boxes.some(b=>box[0]<b[2] && box[2]>b[0] && box[1]<b[3] && box[3]>b[1]),t);
    boxes.push(box);
  }
  assert.equal(boxes.length,rows.length-1);
});
