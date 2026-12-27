// TemperatureDialog uses the lower endpoint on X and upper endpoint on Y.
(function(root) {
  "use strict";
  const labels={drift:"Max ΔB (µT)",field:"B_RESET (µT)",sigma:"1σ (µT)",
    beta:"β",frac:"FRAC",q:"q",neighbors:"Neighbors"};
  const palette=["440154","482475","414487","355f8d","2a788e","21918c","22a884","44bf70","7ad151","bddf26","fde725"];
  const fmt=v=>Number.isFinite(v)?String(+v.toPrecision(5)):"—";
  const escape=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  function color(f) {
    const n=Math.max(0,Math.min(1,f))*10,i=Math.min(9,Math.floor(n));
    const rgb=[0,2,4].map(k=>{
      const a=parseInt(palette[i].slice(k,k+2),16),b=parseInt(palette[i+1].slice(k,k+2),16);
      return Math.round(a+(b-a)*(n-i));
    });
    return "rgb("+rgb.join(",")+")";
  }
  function plot(name,steps,windows,chosen,key) {
    const ix=new Map(steps.map((v,i)=>[v,i])),n=steps.length;
    const reverse=["drift","sigma","beta"].includes(key);
    const shade=f=>color(reverse?1-f:f);
    let lo=Infinity,hi=-Infinity;
    for(const w of windows) if(Number.isFinite(w[key])) {
      lo=Math.min(lo,w[key]); hi=Math.max(hi,w[key]);
    }
    const valid=lo<=hi,title=valid?name+" · "+labels[key]:"No values for this metric";
    const size=300,cell=size/n,left=66,top=49,bottom=top+size;
    const x=i=>left+i*cell,y=i=>bottom-(i+1)*cell;
    const text=(a,b,t,attrs="")=>'<text x="'+a+'" y="'+b+'" '+attrs+'>'+escape(t)+'</text>';
    const rotated=(a,b,t,angle)=>text(0,0,t,'transform="translate('+a+' '+b+') rotate('+angle+')"');
    const titleFit=title.length>43?' textLength="440" lengthAdjust="spacingAndGlyphs"':'';
    let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 424" font-family="Arial, sans-serif" font-style="normal" font-size="16" text-anchor="middle" role="group" aria-label="'+escape(title)+'">'+
      '<title>'+escape(title)+'</title><rect width="480" height="424" fill="white"/>'+
      text(240,26,title,'font-size="18" font-weight="bold"'+titleFit)+
      '<rect x="66" y="49" width="300" height="300" fill="#e1e3e5" stroke="#333"/>';
    let marker="";
    windows.forEach((w,i)=>{
      const a=x(ix.get(w.lower)),b=y(ix.get(w.upper)),v=w[key];
      const fill=Number.isFinite(v)?shade(hi===lo ? .5:(v-lo)/(hi-lo)):"#e1e3e5";
      const caption=w.lower+"–"+w.upper+" °C · "+labels[key]+" "+fmt(v);
      const box=' x="'+a+'" y="'+b+'" width="'+cell+'" height="'+cell+'"';
      const active=chosen && chosen.lower===w.lower && chosen.upper===w.upper;
      svg+='<rect'+box+' data-cell="'+i+'" role="button" tabindex="0" aria-pressed="'+!!active+
        '" aria-label="'+escape(caption)+'" cursor="pointer" fill="'+fill+'" stroke="white" stroke-width="'+Math.min(.6,cell*.06)+'"><title>'+escape(caption)+'</title></rect>';
      if(active) marker='<rect'+box+' fill="none" stroke="#f45225" stroke-width="3" pointer-events="none"/>';
    });
    svg+=marker;
    const count=Math.min(9,n);
    for(let i=0;i<count;i++) {
      const k=Math.floor(i*(n-1)/Math.max(1,count-1)),a=x(k)+cell/2,b=y(k)+cell/2;
      svg+=text(left-9,b+5,steps[k],'text-anchor="end"')+
        text(0,0,steps[k],'text-anchor="end" transform="translate('+a+' 365) rotate(-45)"');
    }
    svg+=text(216,415,"Lower temperature (°C)")+rotated(16,199,"Upper temperature (°C)",-90);
    if(valid) {
      svg+='<defs><linearGradient id="dvk-scale" x1="0" y1="1" x2="0" y2="0">'+
        palette.map((_,i)=>'<stop offset="'+i/10+'" stop-color="'+shade(lo===hi ? .5 : i/10)+'"/>').join("")+
        '</linearGradient></defs><rect x="383" y="79" width="14" height="240" fill="url(#dvk-scale)"/>';
      for(let i=0;i<(lo===hi?1:5);i++) {
        const f=lo===hi ? .5:i/4,v=String(+(lo+f*(hi-lo)).toPrecision(3));
        svg+=text(401,324-240*f,v,'font-size="15" text-anchor="start"'+(v.length>5?' textLength="49" lengthAdjust="spacingAndGlyphs"':''));
      }
      svg+=rotated(470,199,labels[key],-90);
    }
    return svg+"</svg>";
  }
  function render(sample,windows,chosen,apply,save) {
    const host=document.getElementById("heatmap");
    if(!host.querySelector("select")) host.innerHTML=
      '<div class="row spread"><label>Heatmap <select id="mapMetric">'+
      Object.entries(labels).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join("")+
      '</select></label><select class="oneFormat" id="mapFormat" aria-label="Heatmap format"><option>SVG</option><option>PNG</option><option>PDF</option></select><button id="saveMap">Export heatmap</button></div>'+
      '<div id="mapScroll"><div id="mapImage"></div></div>'+
      '<p>Tap a valid cell or a table row to select its range. Orange outlines the current fit when present. Gray means no value. Scroll sideways on dense maps.</p>'+
      '<p id="mapDetails" aria-live="polite"></p>';
    const select=document.getElementById("mapMetric"),image=document.getElementById("mapImage");
    const steps=Engine.steps(sample);
    function draw() {
      const svg=plot(sample.name,steps,windows,chosen,select.value);
      image.style.minWidth=Math.min(3800,Math.max(260,steps.length*36))+"px";
      image.style.maxWidth=Math.max(650,parseInt(image.style.minWidth,10))+"px";
      image.innerHTML=svg;
      image.firstElementChild.style.display="block";
      image.firstElementChild.style.width="100%";
      const w=windows.find(w=>w.lower===chosen.lower && w.upper===chosen.upper);
      document.getElementById("mapDetails").textContent=w?
        w.lower+"–"+w.upper+" °C · "+labels[select.value]+" "+fmt(w[select.value])+" · B_RESET "+fmt(w.field)+" µT · "+w.neighbors+" neighbors":
        "The current range is outside the candidate set.";
      const button=document.getElementById("saveMap");
      button.disabled=!windows.length;
      button.onclick=()=>save("DVK-temperature-"+select.value,document.getElementById("mapFormat").value.toLowerCase(),svg);
    }
    function activate(e) {
      const cell=e.target.closest("[data-cell]");
      if(!cell) return;
      e.preventDefault();
      const w=windows[+cell.dataset.cell];
      apply(w.lower,w.upper);
      const row=document.querySelector("#candidates tr.current");
      if(row) row.parentElement.closest(".scroll").scrollTop=Math.max(0,row.offsetTop-52);
    }
    image.onclick=activate;
    image.onkeydown=e=>{if(e.key==="Enter" || e.key===" ") activate(e);};
    select.onchange=draw;
    draw();
  }
  root.Heatmap={render,plot};
})(globalThis);

