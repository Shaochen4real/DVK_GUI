// Orthogonal projections follow Specimen._zplot in src/mqPintGUI.py,
// including its component order, signs, axis captions and arrow orientation.
(function (root) {
  "use strict";
  const labels=root.TemperatureLabels || require("./temperature-labels.js");
  const finite = Number.isFinite;
  const plotTitle = round => "Zijderveld · " + (round === 1 ? "NRM" : "CoRM");
  const colors = ["#E45F2B", "#2A88FA"];
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const pos = n => Number(n.toFixed(3));
  const superscript = n => String(n).split("").map(c => "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"["-0123456789".indexOf(c)]).join("");

  // The dominant eigenvector of the centered 2D scatter matrix gives the
  // same axis as PCA(n_components=1). Point the tip toward the first step.
  function arrow(rows) {
    if (rows.length < 2) return null;
    const cx = rows.reduce((s,p) => s+p.x,0)/rows.length;
    const cy = rows.reduce((s,p) => s+p.y,0)/rows.length;
    let xx=0, yy=0, xy=0, radius=0;
    for (const p of rows) {
      const x=p.x-cx, y=p.y-cy;
      xx+=x*x; yy+=y*y; xy+=x*y;
      radius=Math.max(radius,Math.hypot(x,y));
    }
    if (!radius) return null;
    const theta=Math.atan2(2*xy,xx-yy)/2;
    let dx=radius*Math.cos(theta), dy=radius*Math.sin(theta);
    if ((rows[0].x-cx)*dx+(rows[0].y-cy)*dy < 0) { dx=-dx; dy=-dy; }
    return {tip:{x:cx+dx,y:cy+dy},tail:{x:cx-dx,y:cy-dy}};
  }

  function tickStep(span) {
    const extent=Math.max(span,1e-10);
    const magnitude=10**Math.floor(Math.log10(extent)), n=extent/magnitude;
    const step=magnitude*(n<1.5 ? 0.5 : n<3 ? 1 : n<7 ? 2 : 5);
    return span/step<4 ? step/2 : step;
  }

  function draw(sample,fit,round,style={}) {
    const title=plotTitle(round);
    const legend="Filled circles show N and open circles show UP. Orange and blue rings mark the selected steps. Each arrow shows the principal axis of its selected projection and points toward the first selected step. Temperatures are in °C and moments are in A·m².";
    const rows=sample["r"+round].filter(p => Array.isArray(p.v) && p.v.length===3 && p.v.every(finite) && finite(p.t));
    const series=["N","UP"].map((name,i) => rows.map(p => ({name,t:p.t,x:p.v[0],y:-p.v[i+1]})));
    const points=series.flat();
    const selected=p => p.t>=fit.lower && p.t<=fit.upper;
    const parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 370" role="img" font-family="Arial, sans-serif" font-style="normal" font-size="15" fill="#111">',
      '<title>'+title+'</title><desc>'+legend+'</desc><rect width="420" height="370" fill="white"/>',
      '<text x="14" y="24" font-size="18" font-weight="bold">'+title+'</text>'];
    const finish=() => ({title,legend,points,svg:parts.join("")+"</svg>"});
    if (!points.length) {
      parts.push('<text x="210" y="185" text-anchor="middle">No directional data available</text>');
      return finish();
    }
    let xmin=0,xmax=0,ymin=0,ymax=0;
    for (const p of points) {
      xmin=Math.min(xmin,p.x); xmax=Math.max(xmax,p.x);
      ymin=Math.min(ymin,p.y); ymax=Math.max(ymax,p.y);
    }
    const step=tickStep(Math.max(xmax,ymax)-Math.min(xmin,ymin));
    xmin-=step; xmax+=step; ymin-=step; ymax+=step;
    const exp=Math.floor(Math.log10(step)), sci=Math.abs(exp)>=2;
    const unit="("+(sci ? "×10"+superscript(exp) : "")+"A·m²)";
    const tick=i => String(Number((i*step/(sci ? 10**exp : 1)).toPrecision(6))).replace("-","−");
    // Keep the same physical scale in both directions and across range changes.
    const scale=Math.min(314/(xmax-xmin),268/(ymax-ymin));
    const X=x=>pos(206+(x-(xmin+xmax)/2)*scale);
    const Y=y=>pos(207-(y-(ymin+ymax)/2)*scale);
    const x0=X(0),y0=Y(0);
    const projected=series.map(track=>track.map(p=>[X(p.x),Y(p.y),p.t]));
    const radius=style.radius??5.3;
    const segments=projected.flatMap(track=>labels.track(track,radius));
    const boxes=[];
    segments.push([[X(xmin),y0],[X(xmax),y0],2],[[x0,Y(ymin)],[x0,Y(ymax)],2]);
    const label=(x,y,text,attrs="") => parts.push('<text x="'+pos(x)+'" y="'+pos(y)+'" '+attrs+'>'+text+'</text>');
    const path=(d,attrs='stroke="#111" fill="none"')=>parts.push('<path d="'+d+'" '+attrs+'/>');
    path("M"+X(xmin)+" "+y0+"H"+X(xmax)+"M"+x0+" "+Y(ymin)+"V"+Y(ymax));
    const nx=clamp(x0,104,315),ny=Y(ymax)-12,ex=X(xmax)+29,ey=clamp(y0,111,289);
    const north="N ● UP ○ "+unit,east="E "+unit;
    const nw=labels.width(north,16)/2,ew=labels.width(east,16)/2;
    label(nx,ny,north,'text-anchor="middle" font-size="16"');
    parts.push('<text transform="translate('+pos(ex)+' '+ey+') rotate(90)" text-anchor="middle" font-size="16">'+east+'</text>');
    boxes.push([nx-nw-2,ny-16,nx+nw+2,ny+5],[ex-6,ey-ew-2,ex+16,ey+ew+2]);

    // Keep ticks together on the less crowded side of each axis.
    function ticks(horizontal,min,max) {
      const entries=[];
      for(let i=Math.ceil(min/step-1e-9);i<=Math.floor(max/step+1e-9);i++) {
        if(i) entries.push({at:horizontal?X(i*step):Y(i*step),text:tick(i)});
      }
      function side(sign) {
        const items=entries.map(({at,text})=>{
          const half=labels.width(text,15)/2;
          const x=horizontal?at:x0-sign*(half+9),y=horizontal?y0+sign*15:at;
          return {at,x,y,text,box:[x-half-2,y-9,x+half+2,y+9]};
        });
        const cost=items.filter(item=>segments.some(seg=>labels.hits(item.box,seg))).length;
        return {items,cost,sign};
      }
      const normal=side(1),other=side(-1);
      const {items,sign}=normal.cost<=other.cost?normal:other;
      for(const {at,x,y,text,box} of items) {
        path(horizontal?"M"+at+" "+y0+"v"+5*sign:"M"+x0+" "+at+"h"+(-5*sign));
        label(x,y+5,text,'text-anchor="middle"');
        boxes.push(box);
      }
    }
    ticks(true,xmin,xmax);
    ticks(false,ymin,ymax);
    for (const [i,track] of series.entries()) {
      path(track.map((p,j)=>(j?"L":"M")+X(p.x)+" "+Y(p.y)).join(""));
      for (const p of track) {
        const at=' cx="'+X(p.x)+'" cy="'+Y(p.y)+'"';
        parts.push('<circle'+at+' r="4.6" fill="'+(i?"white":"black")+'" stroke="black"><title>'+p.name+" · "+p.t+' °C</title></circle>');
        if (selected(p)) parts.push('<circle'+at+' r="5.3" fill="none" stroke="'+colors[i]+'" stroke-width="1.6"/>');
      }
    }
    for (const [i,track] of series.entries()) {
      const axis=arrow(track.filter(selected));
      if (!axis) continue;
      const x=X(axis.tip.x),y=Y(axis.tip.y),a=X(axis.tail.x),b=Y(axis.tail.y);
      const length=Math.hypot(x-a,y-b);
      if (length<1) continue;
      segments.push([[x,y],[a,b],6]);
      const head=Math.min(15,length/2),angle=Math.atan2(y-b,x-a)*180/Math.PI;
      parts.push('<g opacity=".63" fill="'+colors[i]+'" transform="translate('+x+" "+y+') rotate('+angle+')">');
      path("M0 0L-"+head+" "+head*.4+"V1.8H-"+length+"V-1.8H-"+head+"V-"+head*.4+"Z","");
      parts.push("</g>");
    }
    // Both projections have the same E values and number of measurements.
    const strength=series.map(track=>track.reduce((sum,p)=>sum+p.y*p.y,0));
    const dominant=strength[1]>strength[0]?1:0;
    parts.push(labels.draw({points:projected[dominant],segments,boxes,radius,origin:x0,
      projection:series[dominant][0].name,bounds:[4,35,416,366],size:style.combined?12.5:14}));
    return finish();
  }

  root.Zij=Object.freeze({draw,plotTitle});
  if (typeof module!=="undefined") module.exports={draw,arrow,tickStep};
})(globalThis);

