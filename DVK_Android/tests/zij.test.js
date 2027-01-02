"use strict";
const test=require("node:test"), assert=require("node:assert/strict");
const {draw,arrow,tickStep}=require("../assets/zij.js");
const sample=require("../assets/input.js").demo()[0];
const fit={lower:100,upper:400};
// Reference endpoints from mqPintGUI._arrow(_zijderveld_points(IZZI)[1:5,...]).
const expected=[
  [6.00966347025181e-7,-2.883331261251818e-7,2.4247625127417646e-7,-1.1333068666598884e-7],
  [6.010322878262986e-7,-6.955226526933591e-7,2.424103104730588e-7,-3.1287187246133944e-7],
  [6.473713686438085e-7,-3.8376324329597317e-7,2.658335013576509e-7,-1.5349611866754915e-7],
  [6.476052452434246e-7,-8.130798318378914e-7,2.6559962475803483e-7,-3.718825750684894e-7]
];
for (const round of [1,2]) test("R"+round+" desktop projections and PCA arrows",()=>{
  const result=draw(sample,fit,round);
  assert.equal(result.title,round===1 ? "Zijderveld · NRM" : "Zijderveld · CoRM");
  assert.equal(result.points.length,14);
  assert.match(result.svg,/N ● UP ○ \(×10⁻⁷\s*A·m²\)/);
  assert.match(result.svg,/>NRM</);
  assert.equal(result.svg.match(/r="5.3"/g).length,8);
  assert.doesNotMatch(result.svg,/NaN|Infinity/);
  for (const [i,name] of ["N","UP"].entries()) {
    const rows=result.points.filter(p=>p.name===name);
    const {tip,tail}=arrow(rows.slice(1,5));
    [tip.x,tip.y,tail.x,tail.y].forEach((v,j)=>assert.ok(Math.abs(v-expected[(round-1)*2+i][j])<1e-19));
  }
  const full=draw(sample,{lower:0,upper:580},round);
  assert.deepEqual(full.points,result.points);
  assert.notEqual(full.svg,result.svg);
});
test("degenerate selections and axis spacing",()=>{
  assert.equal(arrow([{x:1,y:0}]),null);
  assert.equal(arrow([{x:1,y:0},{x:1,y:0}]),null);
  assert.equal(tickStep(1.35e-6),2.5e-7);
});


