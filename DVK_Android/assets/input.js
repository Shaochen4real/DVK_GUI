/* Offline RESET import. See src/data_read_convert.py for desktop conventions. */
(function (root) {
  "use strict";
  const fail = message => { throw new Error(message); };
  const required = ["specimen","treatment","treatment_type","moment","dec_s","inc_s"];
  const maxBytes = 24 * 1024 * 1024;

  function delimited(text) {
    text = text.replace(/^\uFEFF/, "").trim();
    const header = text.split(/[\r\n]/, 1)[0];
    const sep = ["\t", ",", ";"].find(s => header.includes(s));
    const rows = [];
    let row = [], field = "", quoted = false;
    for (let i = 0; i <= text.length; i++) {
      const ch = i === text.length ? "\n" : text[i];
      if (ch === '"') {
        if (quoted && text[i+1] === '"') { field += '"'; i++; }
        else quoted = !quoted;
      } else if (!quoted && (ch === "\r" || ch === "\n")) {
        row.push(field.trim());
        if (row.some(Boolean)) rows.push(row);
        row = []; field = "";
      } else if (!quoted && (sep ? ch === sep : /\s/.test(ch))) {
        if (sep || field) row.push(field.trim());
        field = "";
      } else field += ch;
    }
    if (quoted) fail("A quoted field is missing its closing quotation mark.");
    return rows;
  }

  const unitHeaders = new Map([
    ["treatment (°c)", "treatment"], ["moment (a·m²)", "moment"],
    ["lab_f (µt)", "lab_f"], ["lab_f (μt)", "lab_f"],
    ["dec_s (°)", "dec_s"], ["inc_s (°)", "inc_s"],
    ["lower temperature (°c)", "lower temperature"], ["upper temperature (°c)", "upper temperature"]
  ]);
  function columnName(value) {
    const name = String(value || "").trim().toLowerCase();
    return unitHeaders.get(name) || name;
  }

  function records(rows, keys, label) {
    if (rows.length < 2) fail(label + " contains no data.");
    const header = Array.from(rows[0], columnName);
    const missing = keys.filter(k => !header.includes(k));
    if (missing.length) fail(label + " is missing required columns " + missing.join(", "));
    const names = header.filter(Boolean);
    if (new Set(names).size !== names.length) fail(label + " contains duplicate column names.");
    return rows.slice(1).map((row, index) => {
      const obj = Object.create(null);
      header.forEach((key, i) => { if (key) obj[key] = String(row[i] || "").trim(); });
      obj.where = label + " row " + (index + 2);
      if (!obj.specimen) fail(obj.where + " is missing a specimen name.");
      return obj;
    });
  }

  function number(row, key) {
    const value = row[key];
    if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(value) || !Number.isFinite(+value))
      fail(row.where + " needs a valid number in " + key + ".");
    return +value;
  }

  function measurement(row) {
    const d = number(row, "dec_s") * Math.PI / 180;
    const inc = number(row, "inc_s");
    const i = inc * Math.PI / 180;
    const y = number(row, "moment"); // A·m², with no rescaling or rounding
    if (y < 0 || Math.abs(inc) > 90) fail(row.where + " has an out-of-range moment or inc_s value.");
    const v = [y*Math.cos(d)*Math.cos(i), y*Math.sin(d)*Math.cos(i), y*Math.sin(i)];
    return {y, v};
  }

  function group(rows, label) {
    const groups = new Map();
    for (const row of records(rows, required, label)) {
      const n = number(row, "treatment"), code = Math.round(n * 10), t = Math.floor(code/10);
      if (n < 0 || Math.abs(code/10 - n) > 1e-7 || code%10 > 4) fail(row.where + " has an unrecognized treatment code.");
      if (!groups.has(row.specimen)) groups.set(row.specimen, {z:new Map(), i:new Map(), checks:0, fields:new Set()});
      const group = groups.get(row.specimen);
      if (code%10 > 1) { group.checks++; continue; }
      const steps = code%10 ? group.i : group.z;
      if (steps.has(t)) fail(row.where + " repeats treatment step " + n);
      steps.set(t, measurement(row));
      if (row.lab_f && number(row, "lab_f") !== 0) group.fields.add(number(row, "lab_f"));
    }
    return groups;
  }

  function primary(group, label) {
    const initial = group.z.get(0);
    if (!initial || !initial.y) fail(label + " needs a nonzero initial moment at treatment = 0.");
    const explicit = group.i.size > 0;
    for (const t of group.i.keys()) if (!t || !group.z.has(t)) fail(label + " has an unmatched in-field step at " + t);
    if (!explicit && group.checks) fail(label + " contains check steps but no in-field steps.");
    return Array.from(group.z.keys()).sort((a,b) => a-b).map(t => {
      const {y,v} = group.z.get(t);
      // For ipRESET the synthesized in-field vector equals the initial vector.
      const induced = explicit && t ? group.i.get(t) : initial;
      if (!induced) fail(label + " is missing in-field step " + t + ".1");
      const delta = induced.v.map((a,j) => a-v[j]);
      const x = Math.hypot(...delta);
      return {t,x,y,v};
    });
  }

  function combine(first, second, fields) {
    const labs = new Map();
    if (fields) for (const row of records(fields, ["specimen","lab_f"], "Laboratory field file")) {
      const value = number(row,"lab_f");
      if (labs.has(row.specimen) && labs.get(row.specimen) !== value) fail(row.specimen + " has conflicting laboratory field values.");
      labs.set(row.specimen, value);
    }
    const a = group(first,"R1"), b = group(second,"R2");
    for (const name of new Set([...a.keys(), ...b.keys()])) {
      if (!a.has(name) || !b.has(name)) fail((a.has(name) ? "R2" : "R1") + " does not contain specimen " + name);
    }
    return Array.from(a, ([name,one]) => {
      const two = b.get(name);
      const values = new Set([...one.fields,...two.fields]);
      if (!labs.has(name) && values.size > 1) fail(name + " has inconsistent lab_f values. Supply a laboratory field file.");
      const field = labs.has(name) ? labs.get(name) : values.values().next().value;
      if (!(field > 0)) fail(name + " requires a positive lab_f value in µT.");
      const r1 = primary(one, name+" R1"), r2 = primary(two, name+" R2");
      const temps = new Set(r2.map(p => p.t));
      if (r1.filter(p => temps.has(p.t)).length < 3) fail(name + " needs at least three temperatures shared by both rounds.");
      return {name,site:name,lab:Number(field.toPrecision(4)),r1,r2,ignoredChecks:one.checks+two.checks};
    });
  }

  function parse(a,b,c) {
    return combine(delimited(a),delimited(b),c == null ? null : delimited(c));
  }

  // The repository's examples/R1.csv and R2.csv are embedded for file:// WebViews.
  const demoText = ["specimen,treatment (°C),treatment_type,moment (A·m²),lab_f (µT),dec_s (°),inc_s (°)\nS01,0,T,1.0e-6,50,25.0,46.0\nS01,100,T,9.3e-7,50,25.8,46.2\nS01,200,T,7.9e-7,50,24.4,46.8\nS01,300,T,6.2e-7,50,27.4,47.8\nS01,400,T,4.1e-7,50,23.8,49.2\nS01,500,T,2.0e-7,50,29.0,51.0\nS01,580,T,4.0e-8,50,23.2,53.2\n", "specimen,treatment (°C),treatment_type,moment (A·m²),lab_f (µT),dec_s (°),inc_s (°)\nS01,0,T,1.18e-6,50,30.0,47.0\nS01,100,T,1.06e-6,50,30.8,47.2\nS01,200,T,9.1e-7,50,29.4,47.8\nS01,300,T,7.3e-7,50,32.4,48.8\nS01,400,T,4.8e-7,50,28.8,50.2\nS01,500,T,2.1e-7,50,34.0,52.0\nS01,580,T,3.5e-8,50,28.2,54.2\n"];

  async function table(file) {
    if (!file || file.size > maxBytes) fail("Choose a file no larger than 24 MiB.");
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (bytes[0] === 80 && bytes[1] === 75) return workbook(bytes);
    if (/\.xls$/i.test(file.name) || bytes[0] === 0xd0 && bytes[1] === 0xcf)
      return root.LegacyTable.read(bytes);
    for (const charset of ["utf-8","gb18030","windows-1252"]) {
      let text;
      try { text = new TextDecoder(charset,{fatal:true}).decode(bytes); }
      catch (_) { continue; }
      return delimited(text);
    }
    fail("Cannot read this text encoding. Save the file as UTF-8 CSV.");
  }

  async function load(a,b,c) {
    return combine(await table(a),await table(b),c ? await table(c) : null);
  }

  // Both XLSX and DVK use ZIP containers. Verify each requested entry before use.
  const crcTable = Uint32Array.from({length:256}, (_,n) => {
    for (let i=0;i<8;i++) n=(n>>>1)^((n&1)?0xedb88320:0);
    return n;
  });
  function crc32(bytes) {
    let crc=0xffffffff;
    for (const byte of bytes) crc=(crc>>>8)^crcTable[(crc^byte)&255];
    return (crc^0xffffffff)>>>0;
  }

  function zipParts(bytes,limit=maxBytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const u16 = p => view.getUint16(p,true), u32 = p => view.getUint32(p,true);
    let tail = bytes.length-22;
    while (tail >= 0 && tail >= bytes.length-65557 && u32(tail) !== 0x06054b50) tail--;
    if (tail < 0 || u32(tail) !== 0x06054b50) fail("The ZIP file is incomplete.");
    const entries = new Map(), decoder = new TextDecoder();
    let p = u32(tail+16), remaining = limit;
    for (let n = u16(tail+10); n > 0; n--) {
      if (u32(p) !== 0x02014b50) fail("This ZIP compression format is unsupported.");
      const length = u16(p+28), name = decoder.decode(bytes.subarray(p+46,p+46+length));
      if (entries.has(name)) fail("Duplicate archive entry " + name);
      entries.set(name,{crc:u32(p+16),offset:u32(p+42),method:u16(p+10),packed:u32(p+20),size:u32(p+24)});
      p += 46 + length + u16(p+30) + u16(p+32);
    }
    return async function read(name,optional=false,entryLimit=limit) {
      const entry = entries.get(name);
      if (!entry && optional) return null;
      if (!entry) fail("The ZIP file is missing " + name);
      const {offset,method,packed,size} = entry;
      if (size > remaining || size > entryLimit) fail("The expanded archive exceeds the mobile size limit.");
      remaining -= size;
      if (u32(offset) !== 0x04034b50) fail("The ZIP file is damaged.");
      const start = offset + 30 + u16(offset+26) + u16(offset+28);
      let data = bytes.subarray(start,start+packed);
      if (method === 8) {
        let inflate;
        try { inflate = new DecompressionStream("deflate-raw"); }
        catch (_) { fail("Update Android System WebView to open compressed files."); }
        const reader = new Blob([data]).stream().pipeThrough(inflate).getReader();
        data = new Uint8Array(size);
        let written = 0;
        for (;;) {
          const {done,value} = await reader.read();
          if (done) break;
          if (written + value.length > size) { await reader.cancel(); fail("The ZIP data exceeds its declared size."); }
          data.set(value,written);
          written += value.length;
        }
        if (written !== size) fail("The ZIP file could not be fully decompressed.");
      } else if (method !== 0 || data.length !== size) fail("This ZIP compression format is unsupported.");
      if (crc32(data)!==entry.crc) fail("Checksum mismatch for " + name);
      return data;
    };
  }

  async function workbook(bytes) {
    const read=zipParts(bytes), decoder=new TextDecoder();
    async function xml(name,optional=false) {
      const data=await read(name,optional);
      if (!data) return null;
      const text = decoder.decode(data);
      if (/<!DOCTYPE/i.test(text)) fail("Workbooks containing a DTD are unsupported.");
      const doc = new DOMParser().parseFromString(text,"application/xml");
      if (doc.getElementsByTagName("parsererror").length) fail("Cannot read the XML in this XLSX file.");
      return doc;
    }
    const all = (node,tag) => Array.from(node.getElementsByTagNameNS("*",tag));
    const rich = node => all(node,"t").map(t => t.textContent).join("");
    const book = await xml("xl/workbook.xml");
    const sheet = all(book,"sheet")[0];
    if (!sheet) fail("The workbook contains no worksheets.");
    const id = sheet.getAttribute("r:id") || sheet.getAttributeNS(
      "http://schemas.openxmlformats.org/officeDocument/2006/relationships","id");
    const rels = await xml("xl/_rels/workbook.xml.rels");
    const rel = all(rels,"Relationship").find(r => r.getAttribute("Id") === id);
    if (!rel || rel.getAttribute("TargetMode") === "External") fail("Cannot read the first worksheet.");
    const path = rel.getAttribute("Target");
    const strings = await xml("xl/sharedStrings.xml",true);
    const shared = strings ? all(strings,"si").map(rich) : [];
    const doc = await xml(path.startsWith("/") ? path.slice(1) : "xl/"+path);
    const rows = [];
    for (const element of all(doc,"row")) {
      const row = [];
      for (const cell of all(element,"c")) {
        const ref = cell.getAttribute("r") || "";
        const letters = ref.match(/^[A-Z]+/);
        let col = row.length;
        if (letters) col = Array.from(letters[0]).reduce((n,c) => n*26+c.charCodeAt(0)-64,0)-1;
        if (col > 16383) fail("The worksheet contains an invalid column number.");
        const type = cell.getAttribute("t"), value = all(cell,"v")[0];
        if (type === "e" || (!value && all(cell,"f").length)) fail(ref + " has no usable value. Recalculate and save the workbook in Excel.");
        const raw = value ? value.textContent : "";
        row[col] = type === "inlineStr" ? rich(cell) : type === "s" ? shared[raw] : raw;
      }
      if (row.some(Boolean)) rows.push(row);
    }
    return rows;
  }
  const api = {parse,load,table,columnName,zipParts,crc32,demoText:() => demoText.slice(),demo:() => parse(...demoText)};
  root.DVKInput = api;
  if (typeof module !== "undefined") module.exports = api;
})(globalThis);
