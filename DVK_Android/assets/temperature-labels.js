// Place labels in SVG coordinates so the WebView and saved images agree.
(function(root) {
  "use strict";
  const ctx=typeof document==="undefined"?null:document.createElement("canvas").getContext("2d");
  function width(text,size) {
    if (!ctx) return size*text.length*(text==="NRM"?.8:.6);
    ctx.font=size+"px Arial, sans-serif";
    return ctx.measureText(text).width;
  }
  const overlaps=(a,b)=>a[0]<b[2] && a[2]>b[0] && a[1]<b[3] && a[3]>b[1];
  const pad=(b,p)=>[b[0]-p,b[1]-p,b[2]+p,b[3]+p];

  // Clip a segment against both pairs of parallel edges. This also handles
  // vertical tracks, single points and fits extending outside the frame.
  function hits(box,[a,b,gap]) {
    let lo=0,hi=1;
    for (let axis=0;axis<2;axis++) {
      const start=a[axis],delta=b[axis]-start;
      const min=box[axis]-gap-start,max=box[axis+2]+gap-start;
      if (!delta) {
        if (min>0 || max<0) return false;
      } else {
        lo=Math.max(lo,(delta>0?min:max)/delta);
        hi=Math.min(hi,(delta>0?max:min)/delta);
        if (hi<lo) return false;
      }
    }
    return true;
  }
  function track(points,radius) {
    const segments=points.map(p=>[p,p,radius+2]);
    for(let i=1;i<points.length;i++) segments.push([points[i-1],points[i],3]);
    return segments;
  }

  // Follow the desktop step selection. Reserve the ends before looking for
  // measured steps near round multiples, then fill gaps where space permits.
  function steps(points,unit) {
    const last=points.length-1;
    if (last<1) return points.map((_,i)=>i);
    const chosen=[0,last],span=points[last][2]-points[0][2];
    if (span<=0 || last===1) return chosen;
    const extent=axis=>{
      const values=points.map(p=>p[axis]);
      return Math.max(...values)-Math.min(...values);
    };
    const count=Math.min(6,Math.max(2,Math.ceil(Math.hypot(extent(0),extent(1))/(45*unit))));
    const target=span/count,base=10**Math.floor(Math.log10(target));
    const step=[1,2,2.5,5,10].map(n=>n*base).reduce((a,b)=>Math.abs(b-target)<Math.abs(a-target)?b:a);
    const first=(Math.floor(points[0][2]/step)+1)*step;
    const targets=[],midpoints=[];
    for(let i=0;i<=2*count;i++) {
      const t=first+i*step;
      if(t<points[last][2]) targets.push(t);
      if(t-step/2<points[last][2]) midpoints.unshift(t-step/2);
    }
    for (const t of targets.concat(midpoints)) {
      if (chosen.length>=count+1) break;
      let closest=-1,distance=Infinity;
      points.forEach(([x,y,temp],i)=>{
        const d=Math.abs(temp-t);
        if (d>=distance || d>step*.45) return;
        if (chosen.some(j=>Math.hypot(points[j][0]-x,points[j][1]-y)<24*unit)) return;
        closest=i;
        distance=d;
      });
      if (closest>=0) chosen.push(closest);
    }
    return chosen;
  }
  const directions=[[1,0],[-1,0],[1,-1],[-1,1],[0,-1],[0,1],[1,1],[-1,-1]];
  const angles=directions.slice();
  for(const ratio of [.35,.7,.15]) for(const x of [1,-1]) for(const y of [1,-1]) {
    angles.push([x,y*ratio],[x*ratio,y]);
  }
  const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
  function crosses([a,b],[c,d]) {
    const side=(p,q,r)=>(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
    return side(a,b,c)*side(a,b,d)<0 && side(c,d,a)*side(c,d,b)<0;
  }
  function layout({points,segments,boxes=[],bounds,size=13,radius=5,projection,origin},alternate=false) {
    const unit=size/9,leaders=[],labels=[],curves=segments.slice(),occupied=boxes.slice();
    const order=projection?steps(points,unit):points.map((_,i)=>i).slice(1);
    if(alternate) order.sort((a,b)=>a%2-b%2);
    function place(p,text,endpoint) {
      const w=width(text,size)/2+1,h=size*.58,side=projection && p[0]<origin?-1:1;
      let fallback=null;
      for(const gap of [Math.max(radius+4,8*unit),15*unit,24*unit,36*unit,48*unit,72*unit]) {
        if(!endpoint && gap>48*unit) break;
        for(const [dx,dy] of gap<15*unit?directions:angles) {
          const x=clamp(p[0]+side*(Math.sign(dx)*w+dx*gap),bounds[0]+w,bounds[2]-w);
          const y=clamp(p[1]+Math.sign(dy)*h+dy*gap,bounds[1]+h,bounds[3]-h);
          const box=[x-w,y-h,x+w,y+h];
          if(occupied.some(b=>overlaps(box,b)) || curves.some(s=>hits(box,s))) continue;
          const edge=[clamp(p[0],x-w,x+w),clamp(p[1],y-h,y+h)];
          if(Math.hypot(p[0]-edge[0],p[1]-edge[1])<Math.max(12*unit,radius+5)) return {x,y,box};
          const leader=[p,edge,0];
          if(occupied.some(b=>hits(b,leader))) continue;
          if(!leaders.some(l=>crosses(leader,l))) return {x,y,box,leader};
          if(!fallback) fallback={x,y,box,leader};
        }
      }
      return fallback;
    }
    for(const [rank,i] of order.entries()) {
      const p=points[i],text=i===0?"NRM":String(p[2]);
      const position=place(p,text,projection && rank<2);
      if(!position) continue;
      const {x,y,box,leader}=position;
      if(leader) {leaders.push(leader);curves.push(leader);}
      occupied.push(pad(box,size<=12?1:2));
      labels.push('<text data-step="'+p[2]+'" x="'+x+'" y="'+(y+size*.35)+'">'+text+'</text>');
    }
    return {labels,leaders,size,radius};
  }
  function draw(options) {
    const {points,projection}=options;
    let best=layout(options);
    // Dense RESET clusters can block later steps. Try alternate steps first
    // before reducing the font, and keep the most complete uniform layout.
    if(!projection && best.labels.length<points.length-1) {
      for(const [size,alternate] of [[best.size,true],[12,false],[12,true]]) {
        const trial=layout({...options,size},alternate);
        if(trial.labels.length>best.labels.length) best=trial;
        if(best.labels.length===points.length-1) break;
      }
    }
    const {labels,leaders,size,radius}=best;
    const lines=leaders.map(([[x,y],[a,b]])=>{
      const d=Math.hypot(a-x,b-y),dx=(a-x)/d,dy=(b-y)/d;
      return '<path stroke="#888" d="M'+(x+dx*(radius+1))+' '+(y+dy*(radius+1))+
        'L'+(a-2*dx)+' '+(b-2*dy)+'"/>';
    });
    return '<g data-projection="'+(projection||"RESET")+'" text-anchor="middle" fill="#595959" font-size="'+size+'">'+
      lines.join("")+labels.join("")+'</g>';
  }
  root.TemperatureLabels={draw,steps,track,hits,width};
  if(typeof module!=="undefined") module.exports=root.TemperatureLabels;
})(globalThis);
