// DVK v1 portable projects, interoperable with src/project_io.py.
(function(root) {
  "use strict";
  const input=root.DVKInput;
  const roles=["r1","r2","labf"], utf8=new TextEncoder();
  const MiB=1024*1024, limit=24*MiB, manifestLimit=2*MiB;
  const fail=message=>{throw new Error(message);};
  const object=v=>v!==null && typeof v==="object" && !Array.isArray(v);
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const extension=name=>(name.match(/\.[^./\\]+$/)||[""])[0].toLowerCase();
  const styles={
    Rresetplot:{IZZImarker:"o",ZIcolor:"#00FF00",linestyle:"-",marksize:8,pcalinestyle:"--",pcalinewidth:3,pcaalpha:0.5,pcacolor:"#000000",araiunit:"Am^2"},
    R1R2MTchange:{R1color:"#0000FF",R2color:"#FF0000",R1marker:"o",R1linestyle:"-",R1linewidth:1,R1marksize:6,R2marker:"o",R2linestyle:"-",R2linewidth:1,R2marksize:6},
    R1zplot:{markersize:8,linewidth:0.7,linestyle:"-"},R2zplot:{markersize:8,linewidth:0.7,linestyle:"-"},
    R1eqplot:{markersize:4,linewidth:1},R2eqplot:{markersize:4,linewidth:1}
  };
  function source(name,bytes) {
    let binary="";
    for (let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {name,base64:btoa(binary)};
  }
  function demo() {
    const [a,b]=input.demoText();
    return {r1:source("R1.csv",utf8.encode(a)),r2:source("R2.csv",utf8.encode(b))};
  }
  async function capture(files) {
    if (!files[0] || !files[1]) fail("Choose both measurement rounds.");
    const sources={};
    for (const [i,role] of roles.entries()) {
      const file=files[i];
      if (!file) continue;
      if (file.size>limit) fail("Each input must be 24 MiB or smaller.");
      let bytes=new Uint8Array(await file.arrayBuffer()), name=file.name || role;
      const ext=extension(name);
      if (bytes[0]===80 && bytes[1]===75) {
        if (ext!==".xlsx") name+=".xlsx";
      } else {
        // pandas selects its separator by extension. Convert mobile-only
        // delimiters and extensions to ordinary CSV for desktop portability.
        const header=new TextDecoder().decode(bytes.subarray(0,4096)).trim().split(/[\r\n]/,1)[0];
        if (!(ext===".csv" && header.includes(",")) &&
            !([".txt",".dat",""].includes(ext) && header.includes("\t"))) {
          const rows=await input.table(file);
          const quote=v=>'"'+String(v).replace(/"/g,'""')+'"';
          bytes=utf8.encode(rows.map(row=>row.map(quote).join(",")).join("\r\n")+"\r\n");
          name=name.slice(0,name.length-ext.length)+".csv";
        }
      }
      if (bytes.length>limit) fail("The converted CSV exceeds 24 MiB.");
      sources[role]=source(name,bytes);
    }
    return sources;
  }

  // Standard stored ZIP entries need no optional compression API for saving.
  function zip(entries) {
    const local=[],central=[];
    let size=0,dirSize=0;
    for (const [path,bytes] of entries) {
      const name=utf8.encode(path), header=new Uint8Array(30+name.length);
      const h=new DataView(header.buffer);
      h.setUint32(0,0x04034b50,true);
      h.setUint16(4,20,true); h.setUint16(6,0x800,true);
      h.setUint16(12,33,true); // 1980-01-01, the earliest DOS date.
      h.setUint32(14,input.crc32(bytes),true);
      h.setUint32(18,bytes.length,true); h.setUint32(22,bytes.length,true);
      h.setUint16(26,name.length,true); header.set(name,30);
      const entry=new Uint8Array(46+name.length), d=new DataView(entry.buffer);
      d.setUint32(0,0x02014b50,true); d.setUint16(4,20,true);
      entry.set(header.subarray(4,30),6); d.setUint32(42,size,true); entry.set(name,46);
      local.push(header,bytes); central.push(entry);
      size+=header.length+bytes.length; dirSize+=entry.length;
    }
    const out=new Uint8Array(size+dirSize+22);
    let pos=0;
    for (const part of [...local,...central]) { out.set(part,pos); pos+=part.length; }
    const end=new DataView(out.buffer,pos);
    end.setUint32(0,0x06054b50,true);
    end.setUint16(8,entries.length,true); end.setUint16(10,entries.length,true);
    end.setUint32(12,dirSize,true); end.setUint32(16,size,true);
    return out;
  }

  const supported=[["n",">="],["beta","<="],["frac",">="]];
  function mobileFilters(saved) {
    const values=[saved.name || "","","",""], extra=[];
    for (const rule of saved.rules || []) {
      if (!Array.isArray(rule) || rule.length!==3 || !Number.isFinite(rule[2])) fail("Invalid project filter.");
      const i=supported.findIndex(([field,op])=>field===rule[0] && op===rule[1])+1;
      if (i && !values[i]) values[i]=String(rule[2]);
      else extra.push(rule);
    }
    return {values,extra};
  }
  function desktopFilters(values,saved) {
    const old=mobileFilters(saved);
    if (same(values,old.values)) return saved;
    const rules=old.extra.slice();
    supported.forEach((pair,i)=>{
      const value=values[i+1];
      if (value==null || value==="") return;
      if (!Number.isFinite(+value)) fail("Enter a numeric screening threshold.");
      rules.push([...pair,+value]);
    });
    return {name:values[0] || "",rules,view:saved.view || (rules.length?"Passed":"All")};
  }
  function mobileRange(sample,bounds) {
    if (!Array.isArray(bounds) || bounds.length!==4 || !bounds.every(Number.isFinite))
      fail("Invalid temperature bounds for "+sample.name);
    const [a,b,c,d]=bounds;
    const full=r=>[r[0].t,r[r.length-1].t];
    if (!(a<b && c<d) || !sample.r1.some(p=>p.t===a) || !sample.r1.some(p=>p.t===b) ||
        ((a!==c || b!==d) && !same(bounds,[...full(sample.r1),...full(sample.r2)])))
      fail("Inconsistent temperature bounds for "+sample.name);
    const second=new Set(sample.r2.map(p=>p.t));
    const common=sample.r1.filter(p=>second.has(p.t) && p.t>=a && p.t<=b);
    if (common.length<2) fail("Too few shared steps in the saved range for "+sample.name);
    return full(common);
  }
  async function open(file) {
    if (!file || file.size>76*MiB) fail("Choose a DVK project no larger than 76 MiB.");
    const read=input.zipParts(new Uint8Array(await file.arrayBuffer()),3*limit+manifestLimit);
    const state=JSON.parse(new TextDecoder().decode(await read("project.json",false,manifestLimit)));
    if (!object(state) || !["DVK","ipRESET"].includes(state.format) || state.version!==1)
      fail("Unsupported DVK project format or version.");
    if (!object(state.inputs) || !state.inputs.r1 || !state.inputs.r2 ||
        Object.keys(state.inputs).some(k=>!roles.includes(k))) fail("Invalid project inputs.");
    if (!object(state.ranges) || !object(state.filters) || !object(state.styles) ||
        !Number.isFinite(state.zoom) || !Object.keys(styles).every(k=>object(state.styles[k])))
      fail("Invalid project settings.");
    const sources={}, files=[], warnings=[];
    for (const role of roles) {
      const name=state.inputs[role];
      if (!name && role==="labf") continue;
      if (typeof name!=="string") fail("Invalid project input name.");
      const ext=extension(name);
      if (!["",".csv",".txt",".dat",".xlsx"].includes(ext))
        fail("Unsupported embedded file "+name+". Convert older XLS files to XLSX or CSV first.");
      const bytes=await read("inputs/"+role+ext,false,limit);
      sources[role]=source(name,bytes);
      files.push(new File([bytes],name));
    }
    const samples=await input.load(...files);
    if (Object.keys(state.ranges).length!==samples.length) fail("Project specimens do not match the embedded files.");
    const ranges=samples.map(s=>mobileRange(s,state.ranges[s.name]));
    if (samples.some((s,i)=>!same(state.ranges[s.name],[...ranges[i],...ranges[i]])))
      warnings.push("The rounds have different endpoints. Mobile uses shared steps and retains the original bounds until you change the range.");
    const index=state.selected===null?0:samples.findIndex(s=>s.name===state.selected);
    if (index<0) fail("The selected specimen is missing from the project.");
    const {values:filters,extra}=mobileFilters(state.filters);
    if (extra.length || state.filters.view==="Failed" || (state.filters.view!=="Passed" && filters.slice(1).some(Boolean)))
      warnings.push("Mobile shows specimens passing supported filters. Other desktop rules and the desktop view are retained when saving.");
    return {samples,index,ranges,filters,sources,projectState:state,demo:false,warnings};
  }

  async function encode(data) {
    const sources=data.sources || (data.demo && demo());
    if (!sources || !sources.r1 || !sources.r2) fail("Reimport both rounds to include the original measurements in a project.");
    const old=data.projectState || {}, inputs={}, ranges=Object.create(null), entries=[];
    for (const role of roles) if (sources[role]) {
      const {name,base64}=sources[role];
      inputs[role]=name;
      entries.push(["inputs/"+role+extension(name),Uint8Array.from(atob(base64),c=>c.charCodeAt(0))]);
    }
    data.samples.forEach((s,i)=>{
      const bounds=data.ranges[i], previous=old.ranges && old.ranges[s.name];
      ranges[s.name]=previous && same(mobileRange(s,previous),bounds) ? previous : [...bounds,...bounds];
    });
    const manifest={format:"DVK",version:1,inputs,ranges,selected:data.samples[data.index].name,
      filters:desktopFilters(data.filters || ["","","",""],old.filters || {}),
      styles:old.styles || styles,zoom:old.zoom || 0.4};
    const json=utf8.encode(JSON.stringify(manifest,null,2));
    if (json.length>manifestLimit) fail("The project settings exceed 2 MiB.");
    return zip([["project.json",json],...entries]);
  }
  root.Projects=Object.freeze({capture,demo,open,encode});
  if (typeof module!=="undefined") module.exports=root.Projects;
})(globalThis);
