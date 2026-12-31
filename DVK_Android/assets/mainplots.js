// Desktop defaults from Resetspecimen._resetplot and _MTchangeplot.
// Keep physical coordinates in the data table. Only tick labels are scaled.
(function(root) {
  "use strict";
  const labels=root.TemperatureLabels || require("./temperature-labels.js");
  function exponent(max) {
    const e = max > 0 ? Math.floor(Math.log10(max)) : 0;
    return Math.abs(e) >= 2 ? e : 0;
  }
  function unit(e) {
    const power = String(e).split("").map(c => c==="-" ? "⁻" : "⁰¹²³⁴⁵⁶⁷⁸⁹"[+c]).join("");
    return "(" + (e ? "×10"+power : "") + "A·m²)";
  }
  function draw(sample, fit, mode, style={}) {
    const mt = mode === "mt", title = mt ? "R1R2MTchange" : "Rresetplot";
    const r2 = new Map(sample.r2.map(p=>[p.t,p]));
    const pairs = sample.r1.filter(p=>r2.has(p.t));
    const selected = p => p.t>=fit.lower && p.t<=fit.upper;
    const end = {x:r2.get(pairs[0].t).y,y:0};
    const series = mt ? ["NRM remaining","CoRM remaining"].map((name,i)=>({
      name,color:i?"#ff0000":"#0000ff",
      points:pairs.map(p=>({name,t:p.t,x:p.t,y:i?r2.get(p.t).y:p.y}))
    })) : [{name:title,color:"#00ff00",points:pairs.map(p=>({
      name:title,t:p.t,x:r2.get(p.t).x,y:p.y
    }))}];
    const points=series.flatMap(s=>s.points);
    const xmax=Math.max(mt?0:end.x,...points.map(p=>p.x)), ymax=Math.max(...points.map(p=>p.y));
    const xe=mt?0:exponent(xmax),ye=exponent(ymax);
    const xlabel=mt?"Temperature (°C)":"CoRM unblock "+unit(xe);
    const ylabel=(mt?"Magnetization ":"NRM remaining ")+unit(ye);
    const legend=mt?"Blue marks NRM remaining and red marks CoRM remaining in the selected range.":
      "Green marks the selected range. The dashed line shows the fit when available. Numbers indicate temperature in °C.";
    const left=67,right=400,top=style.combined?10:42,bottom=312;
    const frame='<rect x="'+left+'" y="'+top+'" width="'+(right-left)+'" height="'+(bottom-top)+'"';
    const xmaxView=(xmax||1)*(mt?1.025:1.1),ymaxView=(ymax||1)*(mt?(style.combined?1.23:1.05):1.1);
    const x=v=>left+v/xmaxView*(right-left),y=v=>bottom-v/ymaxView*(bottom-top);
    const line=(ps,attr="")=>'<polyline fill="none" stroke="black" stroke-width="1.4" points="'+
      ps.map(p=>x(p.x)+","+y(p.y)).join(" ")+'" '+attr+'/>';
    const circle=(cx,cy,color,label,r=4.6)=>'<circle cx="'+cx+'" cy="'+cy+'" r="'+r+
      '" fill="'+color+'" stroke="black" stroke-width="1.2"><title>'+label+'</title></circle>';
    let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 370" role="img" aria-label="'+title+
      '" font-family="Arial, sans-serif" font-style="normal" font-size="14" fill="black"><title>'+title+'</title><desc>'+legend+
      '</desc><rect width="420" height="370" fill="white"/><text x="14" y="24" text-anchor="start" font-size="18" font-weight="bold">'+title+'</text>'+
      frame+' stroke="black" fill="none"/>';
    function ticks(horizontal,max,e) {
      const scale=10**e,limit=max/scale,base=10**Math.floor(Math.log10(limit/5));
      const step=([1,2,2.5,5,10].find(n=>n*base>=limit/6.5)||10)*base;
      for(let i=0;i*step/5<=limit+step*1e-9;i++) {
        const value=i*step/5,major=i%5===0,len=major?6:3;
        const pos=horizontal?x(value*scale):y(value*scale);
        svg+='<path stroke="black" d="'+(horizontal?'M'+pos+' 312v'+len:'M67 '+pos+'h-'+len)+'"/>';
        if(major) svg+=(horizontal?'<text x="'+pos+'" y="335" text-anchor="middle">':
          '<text x="56" y="'+(pos+5)+'" text-anchor="end">')+Number(value.toPrecision(6))+'</text>';
      }
    }
    ticks(true,xmaxView,xe); ticks(false,ymaxView,ye);
    svg+='<text data-axis="x" x="233" y="359" text-anchor="middle" font-size="17">'+xlabel+
      '</text><text data-axis="y" transform="translate(17 '+(top+bottom)/2+') rotate(-90)" text-anchor="middle" font-size="17">'+ylabel+'</text>';
    for(const s of series) svg+=line(s.points);
    const screen=p=>[x(p.x),y(p.y),p.t];
    const anchors=points.map(screen);
    const radius=style.radius??5;
    const segments=mt?[]:labels.track([...anchors,screen(end)],radius);
    if(!mt) {
      svg+=line([points[points.length-1],end])+circle(x(end.x),y(0),"white","Initial CoRM");
      if(Number.isFinite(fit.intercept) && fit.slope && Number.isFinite(-fit.intercept/fit.slope)) {
        let fitLine=[{x:0,y:fit.intercept},{x:-fit.intercept/fit.slope,y:0}];
        if(fit.slope>0) {
          const xs=points.filter(selected).map(p=>p.x);
          fitLine=[Math.min(...xs),Math.max(...xs)].map(x=>({x,y:fit.slope*x+fit.intercept}));
        }
        segments.push([...fitLine.map(screen),2+(style.fitWidth??3)/2]);
        svg+='<defs><clipPath id="reset-frame">'+frame+'/></clipPath></defs>'+
          line(fitLine,'clip-path="url(#reset-frame)" stroke-dasharray="7 4" opacity=".55" ');
      }
    }
    for(const s of series) for(const p of s.points)
      svg+=circle(x(p.x),y(p.y),selected(p)?s.color:"white",p.t+" °C",mt?4.2:5);
    if(mt) {
      series.forEach((s,i)=>{
        const cy=top+20+i*22;
        svg+='<path stroke="black" d="M231 '+cy+'h30"/>'+circle(246,cy,s.color,s.name)+
          '<text x="268" y="'+(cy+5)+'">'+s.name+'</text>';
      });
    } else {
      svg+=labels.draw({points:anchors,segments,radius,size:style.combined?12.5:13,
        bounds:[left+2,top+2,right-2,bottom-2]});
    }
    return {title,points,legend,xlabel,ylabel,svg:svg+"</svg>"};
  }
  root.MainPlots={draw};
})(globalThis);

