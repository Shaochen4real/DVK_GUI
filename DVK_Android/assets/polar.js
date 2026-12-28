// Equal-area diagrams for the selected temperature range. Coordinates in the
// data table are D and I in degrees, independent of the SVG viewport.
(function (root) {
  "use strict";
  const rad = Math.PI / 180, cx = 210, cy = 207, radius = 132;
  const clamp = x => Math.max(-1, Math.min(1, x));
  const fmt = x => Number(x.toFixed(4));
  const unit = (d, i) => [Math.cos(i*rad)*Math.cos(d*rad),
    Math.cos(i*rad)*Math.sin(d*rad), Math.sin(i*rad)];

  function direction(v) {
    if (!Array.isArray(v) || v.length !== 3 || !v.every(Number.isFinite)) return null;
    const length = Math.hypot(...v);
    if (!length) return null;
    return {dec: (Math.atan2(v[1], v[0])/rad + 360) % 360,
      inc: Math.asin(clamp(v[2]/length))/rad};
  }

  function fisher(points) {
    const total = [0,0,0], n = points.length;
    points.forEach(p => unit(p.x, p.y).forEach((a,j) => { total[j] += a; }));
    const r = Math.min(n, Math.hypot(...total));
    if (r <= 1e-14*n) return null;
    const mean = direction(total);
    // The desktop Fisher routine returns 180° for a negative cosine.
    const a = n === 1 ? 1 : 1 - (20 ** (1/(n-1)) - 1) * (n-r)/r;
    return {dec:mean.dec, inc:mean.inc, n, alpha:a < 0 ? 180 : Math.acos(clamp(a))/rad};
  }

  function project(d, i) {
    const r = radius * Math.SQRT2 * Math.sin((90-Math.abs(i))*rad/2);
    return [fmt(cx + r*Math.sin(d*rad)), fmt(cy - r*Math.cos(d*rad))];
  }

  // Match mqPintGUI.alphacirc, including its 201 samples and separate
  // hemisphere polygons closed along the equator when a cone crosses it.
  function regions(mean) {
    if (!mean || !(mean.alpha > 0)) return "";
    const {dec, inc, alpha} = mean;
    const pole = unit(dec,inc), u = unit(dec,inc-90), v = unit(dec+90,0);
    const down = [], up = [];
    for (let k=0; k<=200; k++) {
      const angle = k*Math.PI/100;
      const a = Math.sin(alpha*rad)*Math.cos(angle), b = Math.sin(alpha*rad)*Math.sin(angle);
      const c = alpha === 90 ? 0 : Math.sqrt(Math.max(0,1-a*a-b*b));
      const p = direction(pole.map((w,j) => a*u[j] + b*v[j] + c*w));
      (p.inc > 0 ? down : up).push(p);
    }
    if (down.length && up.length) {
      up.push(...up.splice(0,Math.floor(up.length/2)));
      for (const side of [down,up])
        side.push(...side.slice().reverse().map(p => ({dec:p.dec,inc:0})));
    }
    return [down,up].filter(side => side.length).map(side =>
      '<polygon fill="gray" stroke="gray" opacity=".5" points="' +
      side.map(p => project(p.dec,p.inc).join(",")).join(" ") + '"/>').join("");
  }

  function circle(x,y,inc,label,r=3.7) {
    return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="black" stroke-width="1.3" fill="'+
      (inc<0 ? "white" : "black")+'"><title>'+label+'</title></circle>';
  }

  function star(x,y,inc) {
    const vertices = [];
    for (let j=0; j<10; j++) {
      const r = j%2 ? 3.7 : 9, a = j*Math.PI/5;
      vertices.push(fmt(x+r*Math.sin(a))+","+fmt(y-r*Math.cos(a)));
    }
    return '<polygon stroke="black" stroke-width="1" fill="'+(inc<0 ? "white" : "black")+
      '" points="'+vertices.join(" ")+'"><title>Fisher Mean '+(inc<0 ? "Up" : "Down")+'</title></polygon>';
  }

  function legendRow(mean) {
    const directions = circle(94,36,1,"Down",5)+'<text x="127" y="41">Down</text>'+
      circle(167,36,-1,"Up",5)+'<text x="190" y="41">Up</text>';
    if (!mean) return '<g transform="translate(64 0)">'+directions+'</g>';
    return directions+star(228,36,mean.inc)+'<text x="287" y="41">Fisher mean</text>';
  }

  function grid() {
    let ticks = "";
    for (const d of [0,90,180,270]) {
      for (let i=10; i<=(d===0 ? 90 : 80); i+=10) {
        const [x,y] = project(d,i);
        ticks += "M"+(x-3.5)+","+y+"h7M"+x+","+(y-3.5)+"v7";
      }
    }
    return '<circle cx="'+cx+'" cy="'+cy+'" r="'+radius+'" fill="none" stroke="black" stroke-width="1.4"/>'+
      '<path d="'+ticks+'" fill="none" stroke="gray" stroke-width="1.2"/>'+
      '<text x="210" y="65">0°</text><text x="364" y="212">90°</text>'+
      '<text x="210" y="361">180°</text><text x="52" y="212">270°</text>';
  }

  function draw(sample, fit, round) {
    if (round!==1 && round!==2) throw new Error("Expected round 1 or 2");
    const title = "R"+round+"eqplot", points = [];
    for (const p of sample["r"+round]) {
      if (!(p.t>=fit.lower && p.t<=fit.upper)) continue;
      const dir = direction(p.v);
      if (dir) points.push({name:dir.inc<0 ? "Up" : "Down", t:p.t, x:dir.dec, y:dir.inc});
    }
    const mean = fisher(points);
    const legend = "Equal area. X = declination (°), Y = inclination (°). "+
      (mean ? "Star = Fisher mean (n = "+mean.n+", D = "+mean.dec.toFixed(2)+"°, I = "+
        mean.inc.toFixed(2)+"°). Gray = α95 ("+mean.alpha.toFixed(2)+"°)." :
        points.length ? "No defined Fisher mean." : "No directional data in this range.");
    const coords = points.map(p => project(p.x,p.y));
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 370" role="img" '+
      'font-family="Arial, sans-serif" font-style="normal" font-size="15" text-anchor="middle" fill="black">'+
      '<title>'+title+'</title><desc>'+legend+'</desc><rect width="420" height="370" fill="white"/>'+
      '<text x="14" y="24" text-anchor="start" font-size="18" font-weight="bold">'+title+'</text>'+
      legendRow(mean)+grid()+
      (points.length>1 ? '<polyline stroke="black" stroke-width="1.4" stroke-dasharray="6 3" fill="none" points="'+
        coords.map(p => p.join(",")).join(" ")+'"/>' : "")+
      points.map((p,j) => circle(...coords[j],p.y,p.t+" °C, D = "+p.x.toFixed(2)+"°, I = "+p.y.toFixed(2)+"°")).join("")+
      regions(mean)+(mean ? star(...project(mean.dec,mean.inc),mean.inc) : "")+'</svg>';
    return {svg,points,title,legend,mean};
  }

  root.Polar = Object.freeze({draw});
  if (typeof module !== "undefined") module.exports = root.Polar;
})(globalThis);

