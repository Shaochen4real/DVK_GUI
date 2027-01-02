(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const finite = Number.isFinite;
  const fmt = (v, digits=4) => finite(v) ? String(+v.toPrecision(digits)) : "—";
  const esc = s => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  const filters = ["query","minN","maxBeta","minFrac"];
  const key = "dvk.mobile.v1";
  let data, fits, visible, windows = [], candidates = [], outcomes = [];
  const current = () => data.samples[data.index];
  const interval = w => w.lower + "–" + w.upper;
  function notice(message="") {
    $("notice").textContent = message;
    $("notice").hidden = !message;
    if (message) $("notice").scrollIntoView({block:"nearest"});
  }
  // Keep large source files in IndexedDB. A transaction replaces the dataset
  // and its settings together. Subsequent range changes only write settings.
  let db=null, stored=null;
  function readSession() {
    return new Promise((resolve,reject)=>{
      const request=indexedDB.open("dvk.mobile",1);
      request.onupgradeneeded=()=>request.result.createObjectStore("session");
      request.onerror=()=>reject(request.error);
      request.onsuccess=()=>{
        db=request.result;
        const tx=db.transaction("session");
        const files=tx.objectStore("session").get("dataset");
        const state=tx.objectStore("session").get("state");
        tx.oncomplete=()=>resolve(files.result ? {...files.result,...state.result} : null);
        tx.onabort=()=>reject(tx.error);
      };
    });
  }
  function storageStatus(ok) {
    $("storage").textContent=ok
      ? "DVK saves the latest measurements and ranges on this device. Open Import data to clear them."
      : "Could not retain this session. Save a project or export your results before closing DVK.";
    $("storage").classList.toggle("error",!ok);
    if (!ok) notice($("storage").textContent);
  }
  function persist() {
    data.screen=readRules();
    data.filters = filters.map(id => $(id).value);
    try {
      if (!db) {
        localStorage.setItem(key,JSON.stringify(data));
        storageStatus(true);
        return;
      }
      const session=data;
      const tx=db.transaction("session","readwrite"), store=tx.objectStore("session");
      if (stored!==session) {
        const {ranges,index,filters,...dataset}=session;
        store.put(dataset,"dataset");
      }
      store.put({ranges:session.ranges,index:session.index,filters:session.filters,screen:session.screen,styles:session.styles,zoom:session.zoom},"state");
      tx.oncomplete=()=>{
        stored=session;
        try { localStorage.removeItem(key); } catch (_) {}
        if (data===session) storageStatus(true);
      };
      tx.onabort=()=>{ if (data===session) storageStatus(false); };
    } catch (_) { storageStatus(false); }
  }
  function install(next) {
    if (!next.samples.length) throw Error("No specimens were available for analysis.");
    if (next.demo && !next.sources) next.sources=Projects.demo();
    const ranges = next.samples.map((s,i) => {
      const steps = Engine.steps(s);
      return next.ranges && next.ranges[i] || [steps[0],steps[steps.length-1]];
    });
    fits = next.samples.map((s,i) => {
      try { return Engine.fit(s,...ranges[i]); }
      catch (e) { return {lower:ranges[i][0],upper:ranges[i][1],error:e.message}; }
    });
    data = {...next,ranges};
    filters.forEach((id,i) => { $(id).value = (next.filters || [])[i] || ""; });
    restoreTools();
    $("sample").replaceChildren(...next.samples.map((s,i) => new Option(s.name,i)));
    $("source").textContent = next.demo ? "Example" : "Imported";
    $("startup").hidden = true;
    $("workspace").hidden = false;
    $("files").reset();
    updateFiles();
    projectControls(false);
    toggleImport(false);
    select(next.index || 0);
    if (next.warnings && next.warnings.length) notice(next.warnings.join(" "));
  }
  function projectControls(busy) {
    const available=!!(data && data.sources);
    for (const id of ["openProject","load","demo","r1","r2","lab"]) $(id).disabled=busy;
    $("saveProject").disabled=busy || !available;
    $("projectStatus").textContent=busy ? "Working…" : available || !data
      ? "Portable projects (.dvk)"
      : "This older session has no original files. Export your results, then import both rounds again to save a .dvk project.";
  }
  function mayReplace() {
    return !data || (data.demo && data.ranges.every((r,i)=>{
      const steps=Engine.steps(data.samples[i]);
      return r[0]===steps[0] && r[1]===steps[steps.length-1];
    }) && !data.filters.some(Boolean)) ||
      confirm("Replace the current measurements, ranges and filters? Save a project first if you want to keep them.");
  }
  $("openProject").onchange=async e=>{
    const file=e.target.files[0];
    e.target.value="";
    if (!file || !mayReplace()) return;
    projectControls(true);
    try { install(await Projects.open(file)); }
    catch (e) { notice("Could not open the project. "+e.message); }
    finally { projectControls(false); }
  };
  $("saveProject").onclick=async ()=>{
    notice();
    projectControls(true);
    try { save("DVK-project.dvk","application/octet-stream",await Projects.encode(data)); }
    catch (e) { notice("Could not save the project. "+e.message); }
    finally { projectControls(false); }
  };
  function toggleImport(show) {
    $("import").hidden = !show;
    $("open").setAttribute("aria-expanded",String(show));
    $("open").textContent = show ? "Close import" : "Import data";
    notice();
  }
  $("open").onclick = () => toggleImport($("import").hidden);
  function updateFiles() {
    for (const id of ["r1","r2","lab"]) {
      const input=$(id);
      input.previousElementSibling.textContent=input.files.length ? input.files[0].name : "Choose file";
    }
  }
  $("files").onchange=updateFiles;
  $("files").onsubmit = async e => {
    e.preventDefault();
    if (!$("r1").files.length || !$("r2").files.length) return notice("Choose a file for each measurement round.");
    if (!mayReplace()) return;
    projectControls(true);
    $("load").textContent = "Reading…";
    try {
      const files=["r1","r2","lab"].map(id => $(id).files[0]);
      const samples = await DVKInput.load(...files);
      const sources = await Projects.capture(files);
      install({samples,sources,demo:false});
    } catch (e) { notice(e.message); }
    finally {
      projectControls(false);
      $("load").textContent = "Analyze";
    }
  };
  $("demo").onclick = () => {
    if (!data || data.demo || confirm("Clear the measurements and ranges saved on this device and restore the example?")) {
      install({samples:DVKInput.demo(),demo:true});
    }
  };
  function select(i) {
    notice();
    data.index = i;
    $("sample").value = i;
    $("count").textContent = (i+1) + " of " + fits.length;
    $("prev").disabled = i === 0;
    $("next").disabled = i === fits.length-1;
    $("windows").hidden = true;
    windows = [];
    const steps = Engine.steps(current());
    for (const id of ["low","high"]) $(id).replaceChildren(...steps.map(t => new Option(t,t)));
    render();
  }
  $("sample").onchange = e => select(+e.target.value);
  $("prev").onclick = () => select(data.index-1);
  $("next").onclick = () => select(data.index+1);
  function apply(lower,upper,showSummary=true) {
    try {
      fits[data.index] = Engine.fit(current(),lower,upper);
      data.ranges[data.index] = [lower,upper];
      notice();
      render();
      if (showSummary) $("summary").scrollIntoView({block:"nearest"});
    } catch (e) { notice(e.message + " The previous fit is unchanged."); }
  }
  $("range").onsubmit = e => { e.preventDefault(); apply(+$("low").value,+$("high").value); };
  function render() {
    const s = current(), w = fits[data.index];
    $("name").textContent = s.name;
    $("site").textContent = data.demo ? "Example · RESET" : "RESET";
    $("interval").textContent = interval(w) + " °C";
    $("low").value = w.lower;
    $("high").value = w.upper;
    const stats = [["NRM MAD (°)",w.R1mad_free],["NRM DANG (°)",w.R1dang],["CoRM MAD (°)",w.R2mad_free],["CoRM DANG (°)",w.R2dang],["f_vds",w.fvds],["k′",w.k_prime],["HT slope",w.addk],["Slope ratio",w.k_addk_ratio],["n",w.n],["β",w.beta],["FRAC",w.frac],["q",w.q],["f",w.f],["g",w.g],["Slope",w.slope],["GAP_MAX",w.gapMax]];
    $("summary").innerHTML = w.error ? '<p class="error">'+esc(w.error)+'</p>' :
      '<small>Paleointensity (μT) · ± 2σ</small><div class="field">'+fmt(w.field,5)+
      ' <span>± '+fmt(finite(w.sigma) ? 2*w.sigma : null)+' µT</span></div><small>B<sub>Input</sub> (μT) '+fmt(s.lab)+
      ' · <span id="scatStatus"></span><br>CAL '+(finite(w.cal) ? w.cal.toFixed(4) : "—")+
      '</small><dl class="metrics">'+stats.map(([k,v]) => '<div><dt>'+k+'</dt><dd>'+fmt(v)+'</dd></div>').join("")+'</dl>';
    if (s.ignoredChecks) $("summary").insertAdjacentHTML("beforeend",'<p class="error">Excluded '+Number(s.ignoredChecks)+' check steps. The mobile app analyzes primary steps only.</p>');
    draw();
    batch();
    persist();
  }
  function table(id, headings, rows) {
    $(id).innerHTML = '<table><thead><tr>'+headings.map(h=>'<th scope="col">'+h+'</th>').join("")+
      '</tr></thead><tbody>'+rows.map(({active,cells})=>'<tr'+(active?' class="current"':'')+'>'+cells.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
  }
  function batch() {
    const q = $("query").value.trim().toLowerCase();
    const {rules,view}=readRules();
    const threshold=Engine.scatBetaFromRules(rules);
    outcomes=fits.map((fit,i)=>{
      Engine.updateScat(fit,threshold);
      const entry=record(i);
      return rules.filter(([key,op,limit])=>!finite(entry[key]) || !compare[op](entry[key],limit))
        .map(([key,op,limit])=>fields[key]+" "+(finite(entry[key]) ? entry[key] : "—")+" (requires "+op+" "+limit+")").join(" · ");
    });
    const currentScat=fits[data.index].scat;
    if ($("scatStatus")) $("scatStatus").textContent="SCAT (β = "+threshold+") "+
      (currentScat == null ? "—" : currentScat ? "pass" : "fail");
    if (!$("windows").hidden) showWindows();
    visible=fits.map((_,i)=>i).filter(i=>data.samples[i].name.toLowerCase().includes(q) &&
      (view==="All" || (view==="Failed")===Boolean(outcomes[i])));
    $("matched").textContent = visible.length + " / " + fits.length + " shown";
    $("export").disabled = !visible.length;
    table("results",["Specimen","Range (°C)","B (µT)","2σ (µT)","n","β","FRAC","SCAT","CAL","Outcome","Reason"],visible.map(i=>{
      const w=fits[i];
      return {active:i===data.index,cells:['<button data-index="'+i+'">'+esc(data.samples[i].name)+'</button>', interval(w),
        w.error ? "Fit failed" : fmt(w.field),fmt(finite(w.sigma)?2*w.sigma:null),fmt(w.n),fmt(w.beta),fmt(w.frac),scatValue(w) ?? "—",fmt(w.cal),outcomes[i]?"Failed":"Passed",esc(outcomes[i])]};
    }));
  }
  filters.forEach(id => $(id).oninput = () => { batch(); persist(); });
  $("results").onclick = e => {
    if (e.target.dataset.index == null) return;
    select(+e.target.dataset.index);
    $("summary").scrollIntoView({block:"start"});
  };
  $("search").onclick = () => {
    notice();
    try {
      if (Engine.steps(current()).length > 150 &&
          !confirm("The rounds share more than 150 temperatures. DVK may be unresponsive during the search. Continue?")) return;
      preview=null; candidates = Engine.search(current(),windowScatBeta());
      showWindows();
      $("windows").focus();
      $("windows").scrollIntoView({block:"start"});
    } catch (e) { notice(e.message); }
  };
  let preview=null;
  function chooseRange(lower,upper,scroll) {
    if(!$("previewRange").checked) return apply(lower,upper,scroll);
    preview={lower,upper};
    showWindows();
  }
  $("previewRange").onchange=()=>{preview=null;showWindows();};
  $("commitRange").onclick=()=>{
    if(!preview) return;
    const {lower,upper}=preview; preview=null;
    apply(lower,upper);
  };
  $("windowFilters").oninput=showWindows;
  function scatValue(w) { return w.scat == null ? null : Number(w.scat); }
  function windowScatBeta() {
    const limit=$("betaFilter").value;
    return limit !== "" && +limit >= 0 ? +limit : Engine.scatBetaFromRules(readRules().rules);
  }
  function showWindows() {
    const threshold=windowScatBeta();
    if (candidates.length && candidates[0].scatBeta !== threshold) {
      const points=Engine.paired(current());
      for (const w of candidates) Engine.updateScat(w,threshold,points);
    }
    windows=candidates.filter(w=>w.steps>=+$("stepsFilter").value && w.neighbors>=+$("neighborsFilter").value &&
      (!$("betaFilter").value || (finite(w.beta) && w.beta<=+$("betaFilter").value)) &&
      (!$("fracFilter").value || (finite(w.frac) && w.frac>=+$("fracFilter").value)));
    $("windows").hidden = false;
    $("found").textContent = windows.length + " valid ranges (at least 3 steps) · SCAT β = "+threshold;
    $("saveWindows").disabled = !windows.length;
    if(preview && !windows.some(w=>w.lower===preview.lower && w.upper===preview.upper)) preview=null;
    const chosen = preview || fits[data.index];
    $("commitRange").hidden=!preview;
    table("candidates",["Range (°C)","Max ΔB (µT)","Neighbors","B (µT)","1σ (µT)","n","β","FRAC","SCAT","CAL"],windows.map((w,i)=>({
      active:w.lower===chosen.lower && w.upper===chosen.upper,
      cells:['<button data-index="'+i+'">'+interval(w)+'</button>',fmt(w.drift),w.neighbors,fmt(w.field),fmt(w.sigma),w.n,fmt(w.beta),fmt(w.frac),scatValue(w) ?? "—",fmt(w.cal)]
    })));
    Heatmap.render(current(),windows,chosen,(lo,hi)=>chooseRange(lo,hi,false),saveImage);
  }
  $("closeSearch").onclick = () => { $("windows").hidden = true; $("search").focus(); };
  $("candidates").onclick = e => {
    const w = windows[e.target.dataset.index];
    if (w) chooseRange(w.lower,w.upper,true);
  };
  async function saveImage(name,format,svg) {
    try {
      const mime={svg:"image/svg+xml",pdf:"application/pdf",png:"image/png",jpeg:"image/jpeg",tiff:"image/tiff"}[format];
      save(name+"."+format,mime,await Exports.image(svg,format));
    } catch(e) {notice(e.message);}
  }
  function save(name,mime,content) {
    try {
      if (window.Android) {
        const bytes = typeof content==="string" ? new TextEncoder().encode(content) : content;
        const chunk=192*1024;
        for (let start=0;start<bytes.length;start+=chunk) {
          const end=Math.min(start+chunk,bytes.length);
          let raw="";
          for (let i=start;i<end;i+=8192) raw+=String.fromCharCode(...bytes.subarray(i,Math.min(end,i+8192)));
          if (window.Android.save(name,mime,btoa(raw),end===bytes.length)===false)
            throw Error("Finish any pending export and check free space on this device.");
        }
      } else {
        const a=document.createElement("a");
        a.href=URL.createObjectURL(new Blob([content],{type:mime}));
        a.download=name;
        a.click();
        setTimeout(()=>URL.revokeObjectURL(a.href),30000);
      }
    } catch (e) { notice("Export failed. "+e.message); }
  }
  function csv(name,rows,sep=",") {
    function cell(v) {
      if (v == null) return "";
      if (typeof v === "string" && /^[\s]*[=+@-]/.test(v)) v="'"+v;
      return '"'+String(v).replace(/"/g,'""')+'"';
    }
    save(name,sep===","?"text/csv":"text/tab-separated-values","\ufeff"+rows.map(row=>row.map(cell).join(sep)).join("\r\n")+"\r\n");
  }
  $("export").onclick = () => csv("DVK-results.csv",[
    ["specimen","lab_uT","lower_C","upper_C","B_RESET_uT","2sigma_uT","n","beta","FRAC","q","f","g","SCAT","slope","GAP_MAX","ignored_checks","error","demo","outcome","reason","rules","CAL"],
    ...visible.map(i=>{
      const s=data.samples[i],w=fits[i];
      return [s.name,s.lab,w.lower,w.upper,w.field,finite(w.sigma)?2*w.sigma:null,w.n,w.beta,w.frac,w.q,w.f,w.g,w.scat,w.slope,w.gapMax,s.ignoredChecks,w.error,data.demo,outcomes[i]?"Failed":"Passed",outcomes[i],JSON.stringify(readRules().rules),w.cal];
    })
  ]);
  $("saveWindows").onclick = () => csv("DVK-ranges.csv",[
    ["specimen","lower_C","upper_C","B_RESET_uT","1sigma_uT","n","beta","FRAC","q","max_delta_B_uT","neighbors","demo","SCAT","SCAT_beta","CAL"],
    ...windows.map(w=>[current().name,w.lower,w.upper,w.field,w.sigma,w.n,w.beta,w.frac,w.q,w.drift,w.neighbors,data.demo,scatValue(w),w.scatBeta,w.cal])
  ]);

  $("jumpBatch").onclick = () => {
    $("batch").focus();
    $("batch").scrollIntoView({block:"start"});
  };
  $("jumpTop").onclick = () => {
    $("sample").focus();
    window.scrollTo(0,0);
  };

  // Match the desktop panel order and labels in the desktop app. Keep each exported SVG
  // independent so repeated marker and clip-path IDs cannot collide.
  const plots = [
    ["reset", "RESET", (s,w,style) => MainPlots.draw(s,w,"reset",style)],
    ["mt", "Magnetization versus temperature", (s,w,style) => MainPlots.draw(s,w,"mt",style)],
    ["r1-zij", Zij.plotTitle(1), (s,w,style) => Zij.draw(s,w,1,style)],
    ["r2-zij", Zij.plotTitle(2), (s,w,style) => Zij.draw(s,w,2,style)],
    ["r1-polar", Polar.plotTitle(1), (s,w) => Polar.draw(s,w,1)],
    ["r2-polar", Polar.plotTitle(2), (s,w) => Polar.draw(s,w,2)]
  ];
  const plotKeys=Object.keys(Projects.styles);
  const exportLabels=[...plots.map(p=>p[1]),"All six plots (A4 portrait, 3 rows × 2 columns)"];
  const summary=(i)=>Exports.values(data.samples[i],fits[i]);
  const fieldKeys=["specimen_name","lowerTemp","upperTemp","B_reset","B_resetsigma_2x","RESETlabB","n",
    "R1mad_free","R1dang","R2mad_free","R2dang","beta","frac","q","f","g","gap_max","scat","cal"];
  const extraFields={fvds:"f_vds",k_prime:"k′",kbanc:"Slope",addk:"HT slope",k_addk_ratio:"Slope/HT slope"};
  const fields=Object.assign(Object.fromEntries(fieldKeys.map((k,i)=>[k,Exports.headings[i]])),extraFields);
  delete fields.specimen_name;
  delete fields.RESETlabB;
  function record(i) {
    const w=fits[i];
    return {...w,...Object.fromEntries(summary(i).map((v,j)=>[fieldKeys[j],v])),kbanc:w.slope,
      scat:scatValue(w)};
  }
  const compare={">=":(x,y)=>x>=y,"<=":(x,y)=>x<=y,">":(x,y)=>x>y,"<":(x,y)=>x<y,"=":(x,y)=>x===y,"!=":(x,y)=>x!==y};
  const primary=[["n",">="],["beta","<="],["frac",">="]];
  function addRule([field="n",op=">=",val=""] = []) {
    const row=document.createElement("div");
    row.className="rule";
    row.innerHTML='<select aria-label="Field"></select><select aria-label="Comparison"></select><input type="number" step="any" aria-label="Threshold"><button aria-label="Remove rule">×</button>';
    const [key,test,value,remove]=row.children;
    for(const [k,name] of Object.entries(fields)) key.add(new Option(name,k));
    for(const k of Object.keys(compare)) test.add(new Option(k,k));
    key.value=field; test.value=op; value.value=val;
    remove.onclick=()=>{row.remove();batch();persist();};
    $("rules").appendChild(row);
  }
  function readRules() {
    const rules=[];
    primary.forEach(([field,op],i)=>{
      const v=$(filters[i+1]).value;
      if(v!=="") rules.push([field,op,+v]);
    });
    for(const row of $("rules").children) {
      const [field,op,val]=row.children;
      if(val.value!=="") rules.push([field.value,op.value,+val.value]);
    }
    return {name:$("query").value,rules,view:$("ruleView").value};
  }
  function restoreTools() {
    const stored=data.projectState || {};
    data.styles=data.styles || stored.styles || JSON.parse(JSON.stringify(Projects.styles));
    data.zoom=data.zoom || stored.zoom || .4;
    $("rules").replaceChildren();
    const screen=data.screen || stored.filters || {};
    $("ruleView").value=screen.view || "Passed";
    const seen=new Set();
    for(const rule of screen.rules || []) {
      const [key,op]=rule;
      const j=primary.findIndex(([k,o])=>k===key && o===op);
      if(j>=0 && !seen.has(j)) seen.add(j);
      else if(Object.prototype.hasOwnProperty.call(fields,key) && Object.prototype.hasOwnProperty.call(compare,op)) addRule(rule);
    }
    $("chartPanel").style.setProperty("--plot-size",data.zoom*250+"%");
  }
  $("rules").oninput=$("ruleView").onchange=()=>{batch();persist();};
  $("addRule").onclick=()=>addRule();
  function applyMany(ranges) {
    let count=0;
    const failed=[];
    const indices=new Map(data.samples.map((s,i)=>[s.name,i]));
    for(const [name,lo,hi] of ranges) {
      const i=indices.get(name);
      try {
        if(i==null) throw Error("Unknown specimen");
        const steps=Engine.steps(data.samples[i]);
        if(!steps.includes(lo)||!steps.includes(hi)) throw Error("Missing temperature step");
        fits[i]=Engine.fit(data.samples[i],lo,hi);
        data.ranges[i]=[lo,hi];
        count++;
      } catch(e) { failed.push(name+" — "+e.message); }
    }
    render();
    notice("Applied "+count+" of "+ranges.length+" ranges. "+(failed.length?"Skipped: "+failed.join(" · "):""));
  }
  $("applyAll").onclick=()=>{
    const lo=+$("low").value,hi=+$("high").value;
    if(!(lo<hi)) return notice("Select an increasing temperature interval.");
    if(confirm("Apply "+lo+"–"+hi+" °C to all "+data.samples.length+" specimens? This replaces compatible individual ranges."))
      applyMany(data.samples.map(s=>[s.name,lo,hi]));
  };
  $("tempFile").onchange=async e=>{
    const file=e.target.files[0]; e.target.value="";
    if(!file) return;
    try {
      const [header,...rows]=await DVKInput.table(file);
      const names=header.map(DVKInput.columnName);
      const cols=["specimen","lower temperature","upper temperature"].map(k=>names.indexOf(k));
      if(cols.includes(-1)) throw Error("Expected specimen, lower temperature and upper temperature.");
      const number=v=>v!=null && String(v).trim()!==""?Number(v):NaN;
      applyMany(rows.map(r=>[String(r[cols[0]]),number(r[cols[1]]),number(r[cols[2]])]));
    } catch(e) {notice(e.message);}
  };
  $("viewSource").onclick=async()=>{
    try {
      const source=data.sources && data.sources[$("sourceList").value];
      if(!source) return notice("No separate file is available for this table.");
      const bytes=Uint8Array.from(atob(source.base64),c=>c.charCodeAt(0));
      const [headers,...rows]=await DVKInput.table(new File([bytes],source.name));
      let page=0;
      function showPage() {
        table("raw",headers.map(esc),rows.slice(page*100,page*100+100).map(r=>({cells:r.map(esc)})));
        $("pageCount").textContent=(page+1)+" / "+Math.ceil(rows.length/100);
        $("pageBack").disabled=!page;
        $("pageNext").disabled=page*100+100>=rows.length;
        $("raw").scrollTop=0;
      }
      $("viewTitle").textContent=source.name;
      $("pageBack").onclick=()=>{page--;showPage();};
      $("pageNext").onclick=()=>{page++;showPage();};
      $("closeView").onclick=()=>{$("viewer").close();$("raw").replaceChildren();};
      showPage(); $("viewer").showModal();
    } catch(e) {notice(e.message);}
  };
  function saveTable(name,rows) {
    const format=$("tableFormat").value;
    if(format==="XLSX") save(name+".xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",Exports.workbook(rows));
    else csv(name+(format==="CSV"?".csv":".txt"),rows,format==="CSV"?",":"\t");
  }
  $("tempExport").onclick=()=>saveTable("DVK Temperatures",[["specimen","lower temperature","upper temperature"],
    ...data.samples.map((s,i)=>[s.name,fits[i].lower,fits[i].upper])]);
  $("dataExport").onclick=()=>saveTable("DVK Results",[[...Exports.headings,...Object.values(extraFields),"Fit error"],
    ...fits.map((w,i)=>[...summary(i),w.fvds,w.k_prime,w.slope,w.addk,w.k_addk_ratio,w.error])]);

  function choices(title,values,checkedCount=values.length) {
    const host=document.createElement("div");
    host.innerHTML='<div class="row spread"><strong></strong><div><button>All</button> <button>None</button></div></div><div class="checks"></div>';
    host.querySelector("strong").textContent=title;
    const boxes=values.map((value,i)=>{
      const label=document.createElement("label"),box=document.createElement("input");
      box.type="checkbox"; box.checked=i<checkedCount; box.value=i;
      label.append(box,document.createTextNode(value));
      host.lastChild.appendChild(label);
      return box;
    });
    host.querySelectorAll("button").forEach((b,i)=>b.onclick=()=>{
      boxes.forEach(box=>box.checked=!i);host.dispatchEvent(new Event("change",{bubbles:true}));
    });
    $("choices").appendChild(host);
    return ()=>boxes.filter(b=>b.checked).map(b=>+b.value);
  }
  let canceled=false,busy=false;
  const dialog=$("exportDialog");
  $("figures").onclick=()=>{
    $("choices").replaceChildren();
    const selected=choices("Specimens",data.samples.map(s=>s.name));
    const panels=choices("Figures",exportLabels,plots.length);
    $("imageFormat").value="PNG";
    $("choices").onchange=()=>{
      const n=selected().length*panels().length;
      $("fileCount").textContent=n+" figure"+(n===1?"":"s")+" + Excel summary";
      $("saveFigures").disabled=n===0;
    };
    $("choices").onchange();
    $("saveFigures").onclick=()=>runExport(selected(),panels(),$("imageFormat").value.toLowerCase());
    dialog.showModal();
  };
  $("cancelExport").onclick=()=>{if(busy) canceled=true;else dialog.close();};
  dialog.oncancel=e=>{if(busy){e.preventDefault();canceled=true;}};
  async function runExport(indices,panels,format) {
    const archive=Exports.archive(save);
    canceled=false; busy=true;
    const rows=[[...Exports.headings,...panels.map(j=>exportLabels[j])]];
    const stems=Exports.stems(indices.map(i=>data.samples[i].name));
    const controls=dialog.querySelectorAll("button:not(#cancelExport),input,select");
    controls.forEach(c=>c.disabled=true);
    let count=0;
    try {
      for(const [k,i] of indices.entries()) {
        const s=data.samples[i],fit=fits[i],row=summary(i),stem=stems[k];
        for(const j of panels) {
          $("fileCount").textContent=(++count)+" / "+(indices.length*panels.length)+" · "+s.name;
          await new Promise(resolve=>setTimeout(resolve,0));
          if(canceled) return;
          const combined=j===plots.length;
          const path=(panels.length>1?stem+"/":"")+stem+"_"+(combined?"Combined":plotKeys[j])+"."+format;
          const svg=combined ? Exports.combined(plots.map((p,k)=>styledPlot(s,fit,k,true).svg))
                             : styledPlot(s,fit,j).svg;
          archive.add(path,await Exports.image(svg,format));
          row.push({path});
        }
        rows.push(row);
      }
      if(canceled) return;
      archive.add("Specimen Summary.xlsx",Exports.workbook(rows));
      archive.finish();
      dialog.close();
    } catch(e) {
      canceled=true;
      $("fileCount").textContent="Export failed. "+e.message;
    } finally {
      if(canceled) archive.cancel();
      if(canceled && !$("fileCount").textContent.startsWith("Export failed")) dialog.close();
      controls.forEach(c=>c.disabled=false);
      busy=false;
    }
  }
  $("guide").onclick=()=>openLink("guide");
  $("updates").onclick=()=>openLink("updates");
  function openLink(kind) {
    if(window.Android && Android.openLink) Android.openLink(kind);
    else window.open("https://github.com/Shaochen4real/DVK_GUI/"+(kind==="guide"?"tree/main/DVK_Android":"releases/latest"),"_blank","noopener");
  }


  const dash={"-":"","--":"7 4",":":"2 3","-.":"7 3 2 3"};
  const markers={o:"Circle",s:"Square","^":"Triangle",D:"Diamond",v:"Inverted triangle","+":"Plus",x:"Cross","*":"Star"};
  function styleFields(styles,zoom) {
    $("zoom").value=zoom;
    $("styleFields").replaceChildren();
    plotKeys.forEach((key,index)=>{
      const group=document.createElement("details");
      group.innerHTML="<summary>"+plots[index][1]+"</summary>";
      const grid=document.createElement("div"); grid.className="pair";
      for(const [k,def] of Object.entries(Projects.styles[key])) {
        if(k==="araiunit") continue;
        const label=document.createElement("label");
        label.textContent=k.replace(/^pca/,"Fit ").replace(/^IZZI/,"").replace(/^ZI/,"Selected ")
          .replace(/^(R[12])/,"$1 ").replace("marksize","Marker size").replace("markersize","Marker size")
          .replace("linewidth","Line width").replace("linestyle","Line style").replace("alpha","Opacity");
        const choices=k.endsWith("marker")?markers:k.endsWith("linestyle")?{"-":"Solid","--":"Dashed",":":"Dotted","-.":"Dash-dot"}:null;
        const el=document.createElement(choices?"select":"input");
        el.dataset.plot=key;el.dataset.key=k;
        if(choices) for(const [id,text] of Object.entries(choices)) el.add(new Option(text,id));
        else if(typeof def==="number") {
          el.type="number";el.step="any";el.min="0";el.max=k==="pcaalpha"?"1":"50";el.required=true;
        } else el.type="color";
        el.value=styles[key]?.[k]??def;
        if(choices && !el.value) el.value=def;
        label.appendChild(el); grid.appendChild(label);
      }
      group.appendChild(grid);
      $("styleFields").appendChild(group);
    });
  }
  $("styleOpen").onclick=()=>{styleFields(data.styles,data.zoom);$("styleDialog").showModal();};
  $("cancelStyle").onclick=()=>$("styleDialog").close();
  $("resetStyle").onclick=()=>styleFields(Projects.styles,.4);
  $("saveStyle").onclick=()=>{
    const updated=JSON.parse(JSON.stringify(data.styles));
    for(const el of $("styleFields").querySelectorAll("[data-key]")) {
      if(!el.checkValidity()) {el.closest("details").open=true;el.reportValidity();return;}
      updated[el.dataset.plot][el.dataset.key]=el.type==="number"?+el.value:el.value;
    }
    data.styles=updated; data.zoom=+$("zoom").value;
    $("chartPanel").style.setProperty("--plot-size",data.zoom*250+"%");
    $("styleDialog").close(); render();
  };
  function styledPlot(s,w,index,combined=false) {
    const key=plotKeys[index],defs=Projects.styles[key];
    const settings={...defs,...data.styles[key]};
    const num=k=>finite(settings[k])?Math.max(0,Math.min(50,settings[k])):defs[k];
    // Use the final marker footprint when reserving space for labels.
    const factor=combined?[.47,.5,.47,.47,.72,.72][index]:[.62,.62,.57,.57,.925,.925][index];
    const ringFactor=combined?.53:.67;
    const lineFactor=combined?.75:1;
    const radius=index===0?num("marksize")*factor*(settings.IZZImarker==="o"?1:1.35):
      index===2||index===3?num("markersize")*ringFactor:0;
    const plot=plots[index][2](s,w,{combined,radius,fitWidth:num("pcalinewidth")*lineFactor});
    const doc=new DOMParser().parseFromString(plot.svg,"image/svg+xml");
    const root=doc.documentElement;
    if(root.localName!=="svg") throw Error("Could not render "+plots[index][1]);
    if(combined) {
      // The A4 page supplies its own panel headings and background.
      root.querySelector("text").remove();
      root.querySelector("rect").remove();
      root.setAttribute("font-size","12.5");
      root.querySelectorAll("[data-axis]").forEach(el=>el.setAttribute("font-size","14"));
    }
    const color=k=>/^#[a-f\d]{6}$/i.test(settings[k])?settings[k]:defs[k];
    function stroke(el,k,width) {
      const pattern=dash[settings[k]];
      if(pattern) el.setAttribute("stroke-dasharray",pattern);
      else el.removeAttribute("stroke-dasharray");
      if(width!=null) el.setAttribute("stroke-width",width*lineFactor);
    }
    const paths=root.querySelectorAll("polyline");
    if(index===0) {
      paths.forEach(p=>{
        if(p.hasAttribute("clip-path")) {
          stroke(p,"pcalinestyle",num("pcalinewidth"));
          p.setAttribute("stroke",color("pcacolor"));
          p.setAttribute("opacity",num("pcaalpha"));
        } else stroke(p,"linestyle");
      });
    } else if(index===1) paths.forEach((p,j)=>stroke(p,"R"+(j+1)+"linestyle",num("R"+(j+1)+"linewidth")));
    else if(index<4) root.querySelectorAll('path[stroke="#111"]').forEach(p=>{
      if(p.getAttribute("d").split("L").length>2) stroke(p,"linestyle",num("linewidth"));
    });
    else paths.forEach(p=>p.setAttribute("stroke-width",num("linewidth")*lineFactor));
    const circles=Array.from(root.querySelectorAll("circle"));
    circles.forEach((p,j)=>{
      if(+p.getAttribute("r")>10) return;
      let marker="o",r;
      if(index<2) {
        const round=index===0?"":(j<plot.points.length/2||j===plot.points.length?"R1":"R2");
        const k=round||"IZZI";
        marker=settings[k+"marker"];
        r=num(round+"marksize")*factor;
        if(p.getAttribute("fill")!=="white") p.setAttribute("fill",color((round||"ZI")+"color"));
      } else r=num("markersize")*(index<4 && p.getAttribute("fill")==="none"?ringFactor:factor);
      if(combined) p.setAttribute("stroke-width","1");
      p.setAttribute("r",r);
      if(marker==="o" || !Object.prototype.hasOwnProperty.call(markers,marker)) return;
      const shape=doc.createElementNS(root.namespaceURI,"path");
      const path={s:"M-1 -1H1V1H-1Z",D:"M0 -1.3L1 0L0 1.3L-1 0Z","^":"M0 -1.2L1 1H-1Z",v:"M0 1.2L1 -1H-1Z",
        "+":"M-1 0H1M0 -1V1",x:"M-1 -1L1 1M1 -1L-1 1","*":"M0 -1.3L.3 -.4L1.2 -.4L.5 .2L.8 1.1L0 .55L-.8 1.1L-.5 .2L-1.2 -.4L-.3 -.4Z"};
      shape.setAttribute("d",path[marker]);
      shape.setAttribute("transform","translate("+p.getAttribute("cx")+" "+p.getAttribute("cy")+") scale("+r+")");
      shape.setAttribute("fill",p.getAttribute("fill"));
      shape.setAttribute("stroke",["x","+"].includes(marker) && p.getAttribute("fill")!=="white"?p.getAttribute("fill"):"black");
      shape.setAttribute("vector-effect","non-scaling-stroke");
      p.replaceWith(shape);
    });
    if(index===0 && color("ZIcolor").toLowerCase()!=="#00ff00") plot.legend=plot.legend.replace("Green marks","Filled symbols mark");
    if(index===1) plot.legend="Filled symbols show the selected temperatures. The legend identifies each round.";
    plot.svg=new XMLSerializer().serializeToString(root);
    return plot;
  }


  function draw() {
    const s=current(), w=fits[data.index], panel=$("chartPanel");
    const cards=plots.map(([id,label],index)=>{
      const card=document.createElement("section");
      card.id="plot-"+id;
      card.setAttribute("aria-labelledby",card.id+"-title");
      card.innerHTML='<h2 class="sr-only" id="'+card.id+'-title">'+label+'</h2>';
      try {
        const {svg,title,legend,points,mean}=styledPlot(s,w,index);
        if (!svg) throw Error("No plot is available for this specimen.");
        const img=document.createElement("img");
        img.alt=title || label;
        img.setAttribute("aria-describedby",card.id+"-legend");
        img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(svg);
        card.appendChild(img);
        const description=document.createElement("span");
        description.className="sr-only";
        description.id=card.id+"-legend";
        description.textContent=legend;
        card.appendChild(description);
        card.insertAdjacentHTML("beforeend",
          '<div class="actions"><button class="expand" aria-pressed="false">Enlarge</button>'+
          '<select class="oneFormat" aria-label="Image format"><option>SVG</option><option>PNG</option><option>PDF</option><option>TIFF</option><option>JPEG</option></select><button class="savePlot">Export</button></div>'+
          '<details><summary>View plotted values</summary><div class="scroll" id="points-'+id+'"></div></details>');
        const expand=card.querySelector(".expand");
        expand.onclick=()=>{
          const large=card.classList.toggle("expanded");
          expand.setAttribute("aria-pressed",String(large));
          expand.textContent=large ? "Restore size" : "Enlarge";
          card.scrollIntoView({block:"start"});
        };
        const button=card.querySelector(".savePlot");
        button.setAttribute("aria-label","Export "+label);
        button.onclick=()=>saveImage("DVK-"+id,card.querySelector(".oneFormat").value.toLowerCase(),svg);
        const details=card.querySelector("details");
        details.querySelector("summary").setAttribute("aria-label","View plotted values for "+label);
        if (mean) {
          const stats=document.createElement("p");
          stats.textContent="Fisher mean (n = "+mean.n+") · D = "+mean.dec.toFixed(2)+
            "° · I = "+mean.inc.toFixed(2)+"° · α95 = "+mean.alpha.toFixed(2)+"°";
          details.querySelector("summary").after(stats);
        }
        details.ontoggle=()=>{
          if (!details.open || !card.isConnected || $("points-"+id).hasChildNodes()) return;
          if (!points.length) {
            $("points-"+id).textContent="No plotted measurements are available.";
            return;
          }
          const axes=id.endsWith("-polar") ? ["Declination (°)","Inclination (°)"] :
            id==="mt" ? ["X (°C)","Y (A·m²)"] : ["X (A·m²)","Y (A·m²)"];
          table("points-"+id,["Series","T (°C)",...axes,"In range"],points.map(p=>{
            const active=finite(p.t) && p.t>=w.lower && p.t<=w.upper;
            return {active,cells:[esc(p.name),fmt(p.t,7),fmt(p.x,7),fmt(p.y,7),finite(p.t)?(active?"Yes":"No"):"—"]};
          }));
          $("points-"+id).querySelector("table").setAttribute("aria-label",label+" measurements");
        };
      } catch (e) {
        card.insertAdjacentHTML("beforeend",'<h3>'+label+'</h3><p class="error">'+esc(e.message)+'</p>');
      }
      return card;
    });
    panel.replaceChildren(...cards);
  }
  async function start() {
    projectControls(true);
    try {
      let saved=null;
      try { saved=await readSession(); } catch (_) { db=null; }
      if (!saved) {
        try { saved=JSON.parse(localStorage.getItem(key)); } catch (_) {}
      }
      install(saved || {samples:DVKInput.demo(),demo:true});
    } catch (e) {
      toggleImport(true);
      notice("Could not open the data. "+e.message);
    } finally { projectControls(false); }
  }
  start();
})();

