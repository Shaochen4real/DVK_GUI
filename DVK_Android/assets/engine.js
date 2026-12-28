// Offline counterpart of reset_model.py, spdipr.py and temperature_search.py.
// Temperatures are °C, fields are µT. Both rounds must use the same moment units.
(function (root) {
  "use strict";
  const finite = Number.isFinite;
  const sum = xs => xs.reduce((a, b) => a + b, 0);
  const finiteOrNull = v => finite(v) ? v : null;

  function paired(sample) {
    const second = new Map(sample.r2.map(p => [p.t, p]));
    if (second.size !== sample.r2.length || new Set(sample.r1.map(p => p.t)).size !== sample.r1.length)
      throw new Error("A round contains duplicate primary measurements at the same temperature.");
    return sample.r1.filter(p => finite(p.t) && second.has(p.t))
      .map(p => ({ t: p.t, x: second.get(p.t).x, y: p.y }));
  }

  function steps(sample) {
    return paired(sample).map(p => p.t).sort((a, b) => a - b);
  }

  // VDS includes the final distance to the origin, while the selected
  // numerator covers only differences between the two endpoints.
  function vectorStats(rows, lower, upper) {
    const missing = { frac: null, gapMax: null, total: null };
    if (rows.length < 3 || rows.some(p => !Array.isArray(p.v) ||
        p.v.length !== 3 || !p.v.every(finite))) return missing;
    const distances = rows.slice(1).map((p, i) =>
      Math.hypot(...p.v.map((a, j) => a - rows[i].v[j])));
    const total = sum(distances) + Math.hypot(...rows[rows.length - 1].v);
    const indices = [];
    rows.forEach((p, i) => { if (p.t >= lower && p.t <= upper) indices.push(i); });
    const segment = distances.slice(indices[0], indices[indices.length - 1]);
    const part = sum(segment);
    if (indices.length < 2 || !(part > 0) || !finite(total)) return missing;
    return { frac: part / total, gapMax: Math.max(...segment) / part, total };
  }

  const defaultScatBeta = 0.1;
  function scatBetaFromRules(rules) {
    const bounds = rules.filter(([key,op,v]) =>
      key === "beta" && ["<","<=","="].includes(op) && finite(v) && v >= 0);
    return bounds.length ? Math.min(...bounds.map(rule => rule[2])) : defaultScatBeta;
  }

  function scatter(rows, slope, mx, my, threshold) {
    if (!(threshold >= 0 && threshold < 0.5)) return null;
    const delta = 2 * threshold * Math.abs(slope);
    const a = slope + delta, b = slope - delta;
    const ya = my - a * mx, yb = my - b * mx, xa = -ya / a, xb = -yb / b;
    if (!xa || !xb) return null;
    return rows.every(({x, y}) => x >= 0 && y >= 0 && x <= xa && y <= yb &&
      y >= ya - (ya / xb) * x && y <= yb - (yb / xa) * x);
  }

  function updateScat(fit, threshold, points = fit.points) {
    if (fit.error || fit.scatBeta === threshold) return;
    fit.scatBeta = threshold;
    if (fit.n >= 3) {
      const rows = points.filter(p => p.t >= fit.lower && p.t <= fit.upper);
      const mx = sum(rows.map(p=>p.x))/rows.length, my = sum(rows.map(p=>p.y))/rows.length;
      fit.scat = scatter(rows, fit.slope, mx, my, threshold);
    }
    if (fit.r1) updateScat(fit.r1, threshold);
    if (fit.r2) updateScat(fit.r2, threshold);
  }

  function regression(points, vectors, lab, lower, upper, scatBeta = defaultScatBeta) {
    const rows = points.filter(p => p.t >= lower && p.t <= upper);
    const n = rows.length;
    if (n < 2 || !(lower < upper) || !finite(lower) || !finite(upper))
      throw new Error("Select at least two temperatures shared by both rounds.");
    if (!finite(lab) || lab <= 0) throw new Error("The laboratory field must be a finite positive number.");
    if (rows.some(p => !finite(p.x) || !finite(p.y)) ||
        rows.every(p => p.x === rows[0].x) || rows.every(p => p.y === rows[0].y))
      throw new Error("Cannot fit this range. Check the measurements or adjust the temperature limits.");
    const mx = sum(rows.map(p => p.x)) / n, my = sum(rows.map(p => p.y)) / n;
    const xx = sum(rows.map(p => (p.x - mx) ** 2));
    const yy = sum(rows.map(p => (p.y - my) ** 2));
    const xy = sum(rows.map(p => (p.x - mx) * (p.y - my)));
    const slope = n === 2 ? (rows[1].y - rows[0].y) / (rows[1].x - rows[0].x)
      : Math.sign(xy) * Math.sqrt(yy / xx);
    const intercept = my - slope * mx;
    // Keep the signed estimate for display, export and user-defined filters.
    const field = -slope * lab;
    if (!slope || ![field, slope, intercept, -intercept / slope].every(finite))
      throw new Error("The fitted slope is invalid. Try a different temperature range.");
    const {frac, gapMax, total} = vectorStats(vectors, lower, upper);
    const result = {lower, upper, n, field, slope, intercept, points, frac, gapMax, scatBeta,
      sigma: null, beta: null, f: null, g: null, q: null, scat: null, fvds: null, cal: null};
    if (n === 2) return result;

    // Pearson r² of the actual Arai points, independent of the sign of the slope.
    result.cal = finiteOrNull(Math.min(1, (xy / Math.sqrt(xx) / Math.sqrt(yy)) ** 2));

    // Residual form avoids cancellation for almost perfectly linear data.
    const residual = sum(rows.map(p => ((p.y - my) - slope * (p.x - mx)) ** 2));
    const error = Math.sqrt(residual / ((n - 2) * xx));
    const sigma = error * lab, beta = Math.abs(error / slope);
    if (![sigma, beta, field + 2 * sigma, field - 2 * sigma].every(finite)) throw new Error("Cannot calculate the uncertainty of this fit.");
    const projected = rows.map(p => (p.y + (slope * p.x + intercept)) / 2);
    const span = Math.max(...projected) - Math.min(...projected);
    const f = Math.abs(span / intercept);
    const g = 1 - sum(projected.slice(1).map((y, i) => (y - projected[i]) ** 2)) / span ** 2;
    return Object.assign(result, {sigma, beta, f: finiteOrNull(f), g: finiteOrNull(g),
      q: finiteOrNull(Math.abs(slope) * f * g / error), scat: scatter(rows, slope, mx, my, scatBeta),
      fvds: total ? finiteOrNull(span / total) : null});
  }

  // Jacobi diagonalization of a symmetric 3 x 3 scatter matrix. The largest
  // eigenvector gives the free PCA direction, the smallest initializes Taubin.
  const dot=(a,b)=>sum(a.map((v,i)=>v*b[i]));
  function axes(rows) {
    const V=[[1,0,0],[0,1,0],[0,0,1]];
    const A=V.map((_,i)=>V.map((_,j)=>sum(rows.map(p=>p[i]*p[j]))));
    for(let n=0;n<40;n++) {
      const [i,j]=[[0,1],[0,2],[1,2]].sort(([a,b],[c,d])=>Math.abs(A[c][d])-Math.abs(A[a][b]))[0];
      if(Math.abs(A[i][j])<=Number.EPSILON*Math.max(...A.map((r,k)=>Math.abs(r[k])))) break;
      const theta=Math.atan2(2*A[i][j],A[i][i]-A[j][j])/2,c=Math.cos(theta),s=Math.sin(theta);
      function rotate(r) { [r[i],r[j]]=[c*r[i]+s*r[j],-s*r[i]+c*r[j]]; }
      A.forEach(rotate); V.forEach(rotate);
      for(let k=0;k<3;k++) [A[i][k],A[j][k]]=[c*A[i][k]+s*A[j][k],-s*A[i][k]+c*A[j][k]];
    }
    return A.map((row,i)=>({value:Math.max(0,row[i]),v:V.map(r=>r[i])})).sort((a,b)=>b.value-a.value);
  }
  const center=rows=>rows[0].map((_,i)=>sum(rows.map(p=>p[i]))/rows.length);
  function direction(rows) {
    if(rows.length<3 || rows.some(p=>!p.v || !p.v.every(finite))) return {};
    const vectors=rows.map(p=>p.v),mean=center(vectors);
    const [a,b,c]=axes(vectors.map(p=>p.map((x,i)=>x-mean[i])));
    if(!a.value) return {};
    const ref=vectors[0].map((x,i)=>x-vectors[vectors.length-1][i]);
    const cos=(dot(a.v,ref)<0?-1:1)*dot(a.v,mean)/Math.hypot(...mean);
    return {mad:Math.atan(Math.sqrt((b.value+c.value)/a.value))*180/Math.PI,
      dang:finite(cos)?Math.acos(Math.max(-1,Math.min(1,cos)))*180/Math.PI:null};
  }
  // Match spdipr.AraiCurvature: normalized Taubin initialization and
  // damped least squares in (A,F,theta) coordinates.
  function curvature(rows) {
    if(rows.length<4) return null;
    const mx=Math.max(...rows.map(p=>p.x)),my=Math.max(...rows.map(p=>p.y));
    if(!mx || !my) return null;
    const points=rows.map(p=>[p.x/mx,p.y/my]),[cx,cy]=center(points);
    const xy=points.map(([x,y])=>[x-cx,y-cy]);
    const z=sum(xy.map(p=>dot(p,p)))/rows.length;
    if(!z) return null;
    const [u,v,w]=axes(xy.map(p=>[(dot(p,p)-z)/(2*Math.sqrt(z)),...p]))[2].v;
    if(Math.abs(u)<1e-14) return null;
    const a=cx-v*Math.sqrt(z)/u,b=cy-w*Math.sqrt(z)/u,r=Math.sqrt(z)/Math.abs(u);
    let A=1/(2*r),F=(a*a+b*b-r*r)*A,T=Math.atan2(-b,-a),lambda=.01;
    let variance=sum(points.map(([x,y])=>(Math.hypot(x-a,y-b)-r)**2)),shift=0;
    for(let k=0;k<50;k++) {
      const D=Math.sqrt(1+4*A*F),c=Math.cos(T),s=Math.sin(T);
      const H=[[0,0,0],[0,0,0],[0,0,0]],B=[0,0,0];
      for(const [x0,y] of points) {
        const x=x0+shift,Z=x*x+y*y,U=x*c+y*s,V=-x*s+y*c;
        const t=A*Z+D*U+F,Q=Math.sqrt(4*A*t+1),G=2*t/(Q+1),f=2/(Q+1)*(1-A*G/Q);
        const g=[f*(Z+2*F*U/D)-G*G/Q,f*(2*A*U/D+1),f*D*V];
        for(let i=0;i<3;i++) {
          B[i]+=G*g[i];
          for(let j=0;j<3;j++) H[i][j]+=g[i]*g[j];
        }
      }
      let accepted=false;
      for(let iter=1;iter<20;iter++) {
        const h=Math.sqrt(H[0][0]+lambda),i=H[0][1]/h,j=H[0][2]/h,
          l=Math.sqrt(H[1][1]+lambda-i*i),m=(H[1][2]-i*j)/l,n=Math.sqrt(H[2][2]+lambda-j*j-m*m);
        const p=B[0]/h,q=(B[1]-p*i)/l,dt=(B[2]-p*j-q*m)/(n*n),df=(q-m*dt)/l,da=(p-i*df-j*dt)/h;
        const aa=A-da,ff=F-df,tt=T-dt,dd=Math.sqrt(1+4*aa*ff);
        if(!(dd>=.001)) {
          if(lambda>1) {
            const x=-D*c/(2*A)+1,y=-D*s/(2*A);
            shift++; F=(x*x+y*y-1/(4*A*A))*A; T=Math.atan2(-y,-x); accepted=true; break;
          }
          lambda*=10;continue;
        }
        const loss=sum(points.map(([x0,y])=>{
          const x=x0+shift,t=aa*(x*x+y*y)+dd*(x*Math.cos(tt)+y*Math.sin(tt))+ff;
          return (2*t/(Math.sqrt(4*aa*t+1)+1))**2;
        }));
        if(loss<=variance) {
          const progress=(Math.abs(dd*Math.cos(tt)/aa-D*c/A)+Math.abs(dd*Math.sin(tt)/aa-D*s/A)+
            Math.abs(1/Math.abs(aa)-1/Math.abs(A)))/(1/Math.abs(aa)+1/Math.abs(A));
          A=aa;F=ff;T=tt;variance=loss;lambda*=.04;accepted=true;
          if(progress<1e-6) k=50;
          break;
        }
        lambda*=10;
      }
      if(!accepted) break;
    }
    const scale=-Math.sqrt(1+4*A*F)/(2*A);
    if(!finite(scale)) return null;
    return (scale*Math.cos(T)-shift<=cx && scale*Math.sin(T)<=cy?-2:2)*Math.abs(A);
  }


  function fit(sample, lower, upper) {
    const points = paired(sample);
    const temps = points.map(p => p.t);
    if (lower === undefined) lower = Math.min(...temps);
    if (upper === undefined) upper = Math.max(...temps);
    const result = regression(points, sample.r1, sample.lab, lower, upper);
    const active=p=>p.t>=lower && p.t<=upper;
    result.k_prime=curvature(points.filter(active));
    const last=points[points.length-1],start=sample.r2.find(p=>p.t===points[0].t);
    result.addk=last.x===start.y?null:last.y/(last.x-start.y);
    result.k_addk_ratio=result.addk?result.slope/result.addk:null;
    for (const key of ["r1", "r2"]) {
      const d=direction(sample[key].filter(active));
      result[key.toUpperCase()+"mad_free"]=d.mad;
      result[key.toUpperCase()+"dang"]=d.dang;
      const rows = sample[key];
      try { result[key] = regression(rows, rows, sample[key + "Lab"] || sample.lab, lower, upper); }
      catch (err) { result[key] = null; } // Independent round fits can be undefined.
    }
    return result;
  }

  function search(sample, threshold = defaultScatBeta) {
    const points = paired(sample);
    const temps = points.map(p => p.t).sort((a, b) => a - b);
    const grid = new Map(), ranked = [];
    for (let i = 0; i < temps.length; i++) {
      for (let j = i + 2; j < temps.length; j++) {
        const lower = temps[i], upper = temps[j];
        let result;
        try { result = regression(points, sample.r1, sample.lab, lower, upper, threshold); }
        catch (err) { continue; }
        const {n, field, sigma, beta, frac, q, slope, scat, scatBeta, cal} = result;
        grid.set(i + "," + j, {lower, upper, n, field, sigma, beta, frac, q, slope, scat, scatBeta, cal, steps: j - i + 1});
      }
    }
    grid.forEach((w, key) => {
      const [i, j] = key.split(",").map(Number);
      const changes = [[i-1,j], [i+1,j], [i,j-1], [i,j+1]]
        .map(pair => grid.get(pair.join(","))).filter(Boolean).map(v => Math.abs(w.field - v.field));
      ranked.push(Object.assign(w, {neighbors: changes.length,
        drift: changes.length ? Math.max(...changes) : null}));
    });
    const score = w => w.drift === null ? Infinity : w.drift;
    return ranked.sort((a, b) => score(a) - score(b) || b.steps - a.steps || a.lower - b.lower);
  }

  root.Engine = Object.freeze({steps, fit, search, scatBetaFromRules, updateScat, paired});
  if (typeof module !== "undefined") module.exports = root.Engine;
})(typeof globalThis !== "undefined" ? globalThis : window);
