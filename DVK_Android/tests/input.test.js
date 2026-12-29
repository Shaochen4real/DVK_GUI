"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const input = require("../assets/input.js");
const engine = require("../assets/engine.js");
const read = file => readFileSync(join(__dirname,"../../examples",file),"utf8");
const a = read("R1.csv"), b = read("R2.csv");

test("embedded example matches both project CSVs and laboratory field file", () => {
  const samples = input.parse(a,b,read("lab_field.csv"));
  assert.deepEqual(samples,input.demo());
  assert.equal(samples[0].lab,50);
  assert.equal(samples[0].r1[0].y,1e-6);
  assert.equal(samples[0].r2[0].y,1.18e-6);
  assert.deepEqual(read("temperatures.csv").split(/\r?\n/)[0].split(",").map(input.columnName),
    ["specimen","lower temperature","upper temperature"]);
  assert.ok(Math.abs(samples[0].r2[3].x - 4.516956514816136e-7) < 1e-18);
});

test("SI moments retain fine differences with implicit or explicit in-field steps", () => {
  const header = "specimen,treatment,treatment_type,moment,lab_f,dec_s,inc_s";
  const moments = [1.234567891234567e-6,1.234567890123456e-6,8.987654321e-7,5.123456789e-7];
  for (const explicit of [false,true]) {
    const rows = [header];
    moments.forEach((m,i) => {
      rows.push(`S01,${100*i},T,${m},50,0,0`);
      if (explicit && i) rows.push(`S01,${100*i}.1,T,${moments[0]},50,0,0`);
    });
    const text=rows.join("\n"), [sample]=input.parse(text,text);
    for (const round of [sample.r1,sample.r2]) {
      assert.deepEqual(round.map(p=>p.y),moments);
      assert.equal(round[1].x,moments[0]-moments[1]);
    }
  }
});

test("horizontal moment loss recovers the laboratory field", () => {
  const csv = "specimen,treatment,treatment_type,moment,lab_f,dec_s,inc_s\n" +
    [1,1,.75,.5].map((m,i) => `S01,${100*i},T,${m},50,0,0`).join("\n");
  const [sample] = input.parse(csv,csv);
  const expected = [0,0,.25,.5];
  sample.r2.forEach(({x},i) => assert.ok(Math.abs(x/sample.r2[0].y - expected[i]) < 1e-12));
  assert.ok(Math.abs(engine.fit(sample).field - 50) < 1e-10);
});

test("BOM, quoted identifiers, tab and semicolon delimiters, file API", async () => {
  const rename = s => s.replaceAll("S01",'"Rock""Sample Δ,1"');
  const file = s => new File([s],"data.txt");
  const result = await input.load(file("\ufeff"+rename(a.replaceAll(",","\t"))),
    file(rename(b.replaceAll(",",";"))),file(rename("specimen,lab_f\nS01,45")));
  assert.equal(result[0].name,'Rock"Sample Δ,1');
  assert.equal(result[0].lab,45);
});

test("paired in-field steps match synthetic completion, check steps are counted", () => {
  const paired = a + "\n" + [100,200,300,400,500,580].map(t => "S01,"+t+".1,T,1.0e-6,50,25,46").join("\n")
    + "\nS01,200.2,T,1.0e-6,50,25,46\n";
  const result = input.parse(paired,b)[0];
  assert.deepEqual(result.r1,input.demo()[0].r1);
  assert.equal(result.ignoredChecks,1);
});

test("reject malformed, unmatched, duplicate and ambiguous records", () => {
  assert.throws(() => input.parse(a.replace("moment","m"),b),/moment/);
  assert.throws(() => input.parse(a.replace("9.3e-7","NaN"),b),/moment/);
  assert.throws(() => input.parse(a,b.replaceAll("S01","S02")),/S01/);
  assert.throws(() => input.parse(a+"\nS01,0,T,1,50,0,0",b),/repeats treatment step/);
  assert.throws(() => input.parse(a,b,"specimen,lab_f\nS01,30\nS01,40"),/conflicting laboratory field values/);
  assert.throws(() => input.parse(a.replaceAll(",50,",",,"),b.replaceAll(",50,",",,")),/lab_f/);
});
