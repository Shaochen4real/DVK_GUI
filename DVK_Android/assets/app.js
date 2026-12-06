(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const finite = Number.isFinite;
  const fmt = (v, digits=4) => finite(v) ? String(+v.toPrecision(digits)) : "—";
  const esc = s => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  const filters = ["query","minN","maxBeta","minFrac"];
  const key = "dvk.mobile.v1";
  let data, fits, visible, windows = [];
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
      store.put({ranges:session.ranges,index:session.index,filters:session.filters},"state");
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
    const stats = [["n",w.n],["β",w.beta],["FRAC",w.frac],["q",w.q],["f",w.f],["g",w.g],["Slope",w.slope],["GAP_MAX",w.gapMax]];
    $("summary").innerHTML = w.error ? '<p class="error">'+esc(w.error)+'</p>' :
      '<small>Paleointensity B<sub>RESET</sub> · ± 2σ</small><div class="field">'+fmt(w.field,5)+
      ' <span>± '+fmt(finite(w.sigma) ? 2*w.sigma : null)+' µT</span></div><small>Lab field '+fmt(s.lab)+' µT · SCAT '+(w.scat == null ? "—" : w.scat ? "pass" : "fail")+
      '</small><dl class="metrics">'+stats.map(([k,v]) => '<div><dt>'+k+'</dt><dd>'+fmt(v)+'</dd></div>').join("")+'</dl>';
    if (s.ignoredChecks) $("summary").insertAdjacentHTML("beforeend",'<p class="error">Excluded '+Number(s.ignoredChecks)+' check steps. The mobile app analyzes primary steps only.</p>');
    draw();
    if (!$("windows").hidden) showWindows();
    batch();
    persist();
  }
  function table(id, headings, rows) {
    $(id).innerHTML = '<table><thead><tr>'+headings.map(h=>'<th scope="col">'+h+'</th>').join("")+
      '</tr></thead><tbody>'+rows.map(({active,cells})=>'<tr'+(active?' class="current"':'')+'>'+cells.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
  }
  function batch() {
    const q = $("query").value.trim().toLowerCase();
    const rules = [["minN","n",1],["maxBeta","beta",-1],["minFrac","frac",1]];
    visible = fits.map((w,i)=>i).filter(i => data.samples[i].name.toLowerCase().includes(q) &&
      rules.every(([id,k,sign]) => !$(id).value || (finite(fits[i][k]) && sign*fits[i][k] >= sign*Number($(id).value))));
    $("matched").textContent = visible.length + " / " + fits.length + " shown";
    $("export").disabled = !visible.length;
    table("results",["Specimen","Range (°C)","B (µT)","2σ (µT)","n","β","FRAC"],visible.map(i=>{
      const w=fits[i];
      return {active:i===data.index,cells:['<button data-index="'+i+'">'+esc(data.samples[i].name)+'</button>', interval(w),
        w.error ? "Fit failed" : fmt(w.field),fmt(finite(w.sigma)?2*w.sigma:null),fmt(w.n),fmt(w.beta),fmt(w.frac)]};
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
      windows = Engine.search(current());
      showWindows();
      $("windows").focus();
      $("windows").scrollIntoView({block:"start"});
    } catch (e) { notice(e.message); }
  };
  function showWindows() {
    $("windows").hidden = false;
    $("found").textContent = windows.length + " valid ranges (at least 3 steps)";
    $("saveWindows").disabled = !windows.length;
    const chosen = fits[data.index];
    table("candidates",["Range (°C)","Max ΔB (µT)","Neighbors","B (µT)","1σ (µT)","n","β","FRAC"],windows.map((w,i)=>({
      active:w.lower===chosen.lower && w.upper===chosen.upper,
      cells:['<button data-index="'+i+'">'+interval(w)+'</button>',fmt(w.drift),w.neighbors,fmt(w.field),fmt(w.sigma),w.n,fmt(w.beta),fmt(w.frac)]
    })));
    Heatmap.render(current(),windows,chosen,(lo,hi)=>apply(lo,hi,false),save);
  }
  $("closeSearch").onclick = () => { $("windows").hidden = true; $("search").focus(); };
  $("candidates").onclick = e => {
    const w = windows[e.target.dataset.index];
    if (w) apply(w.lower,w.upper);
  };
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
  function csv(name,rows) {
    function cell(v) {
      if (v == null) return "";
      if (typeof v === "string" && /^[\s]*[=+@-]/.test(v)) v="'"+v;
      return '"'+String(v).replace(/"/g,'""')+'"';
    }
    save(name,"text/csv","\ufeff"+rows.map(row=>row.map(cell).join(",")).join("\r\n")+"\r\n");
  }
  $("export").onclick = () => csv("DVK-results.csv",[
    ["specimen","lab_uT","lower_C","upper_C","B_RESET_uT","2sigma_uT","n","beta","FRAC","q","f","g","SCAT","slope","GAP_MAX","ignored_checks","error","demo"],
    ...visible.map(i=>{
      const s=data.samples[i],w=fits[i];
      return [s.name,s.lab,w.lower,w.upper,w.field,finite(w.sigma)?2*w.sigma:null,w.n,w.beta,w.frac,w.q,w.f,w.g,w.scat,w.slope,w.gapMax,s.ignoredChecks,w.error,data.demo];
    })
  ]);
  $("saveWindows").onclick = () => csv("DVK-ranges.csv",[
    ["specimen","lower_C","upper_C","B_RESET_uT","1sigma_uT","n","beta","FRAC","q","max_delta_B_uT","neighbors","demo"],
    ...windows.map(w=>[current().name,w.lower,w.upper,w.field,w.sigma,w.n,w.beta,w.frac,w.q,w.drift,w.neighbors,data.demo])
  ]);

  $("jumpBatch").onclick = () => {
    $("batch").focus();
    $("batch").scrollIntoView({block:"start"});
  };
  $("jumpTop").onclick = () => {
    $("sample").focus();
    window.scrollTo(0,0);
  };

  // Match Config.PLOT_TITLES in the desktop app. Keep each exported SVG
  // independent so repeated marker and clip-path IDs cannot collide.
  const plots = [
    ["reset", "RESET", (s,w) => MainPlots.draw(s,w,"reset")],
    ["mt", "Magnetization versus temperature", (s,w) => MainPlots.draw(s,w,"mt")],
    ["r1-zij", "Round 1 Zijderveld", (s,w) => Zij.draw(s,w,1)],
    ["r2-zij", "Round 2 Zijderveld", (s,w) => Zij.draw(s,w,2)],
    ["r1-polar", "Round 1 equal-area", (s,w) => Polar.draw(s,w,1)],
    ["r2-polar", "Round 2 equal-area", (s,w) => Polar.draw(s,w,2)]
  ];
  function draw() {
    const s=current(), w=fits[data.index], panel=$("chartPanel");
    const cards=plots.map(([id,label,renderPlot])=>{
      const card=document.createElement("section");
      card.id="plot-"+id;
      card.setAttribute("aria-labelledby",card.id+"-title");
      card.innerHTML='<h2 class="sr-only" id="'+card.id+'-title">'+label+'</h2>';
      try {
        const {svg,title,legend,points}=renderPlot(s,w);
        if (!svg) throw Error("No plot is available for this specimen.");
        const img=document.createElement("img");
        img.alt=title || label;
        img.setAttribute("aria-describedby",card.id+"-legend");
        img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(svg);
        card.appendChild(img);
        const description=document.createElement("p");
        description.id=card.id+"-legend";
        description.textContent=legend;
        card.appendChild(description);
        card.insertAdjacentHTML("beforeend",
          '<div class="actions"><button class="expand" aria-pressed="false">Enlarge</button>'+
          '<button class="savePlot">Export SVG</button></div>'+
          '<details><summary>View plotted values</summary><div class="scroll" id="points-'+id+'"></div></details>');
        const expand=card.querySelector(".expand");
        expand.onclick=()=>{
          const large=card.classList.toggle("expanded");
          expand.setAttribute("aria-pressed",String(large));
          expand.textContent=large ? "Restore size" : "Enlarge";
          card.scrollIntoView({block:"start"});
        };
        const button=card.querySelector(".savePlot");
        button.setAttribute("aria-label","Export "+label+" as SVG");
        button.onclick=()=>save("DVK-"+id+".svg","image/svg+xml",svg);
        const details=card.querySelector("details");
        details.querySelector("summary").setAttribute("aria-label","View plotted values for "+label);
        details.ontoggle=()=>{
          if (!details.open || !card.isConnected || $("points-"+id).hasChildNodes()) return;
          if (!points.length) {
            $("points-"+id).textContent="No plotted measurements are available.";
            return;
          }
          const axes=id.endsWith("-polar") ? ["Declination (°)","Inclination (°)"] :
            id==="mt" ? ["X (°C)","Y (A m²)"] : ["X (A m²)","Y (A m²)"];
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

