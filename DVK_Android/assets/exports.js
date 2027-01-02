// Offline image and spreadsheet exports. All paths are relative to the ZIP root.
(function(root) {
  "use strict";
  const encode=s=>new TextEncoder().encode(s);
  const xml=s=>String(s).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,"").replace(/&/g,"&amp;")
    .replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  const rel="http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  const sheet="http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const relationships=items=>'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+
    items.map(([kind,target],i)=>'<Relationship Id="rId'+(i+1)+'" Type="'+rel+'/'+kind+'" Target="'+xml(target)+'"'+
      (kind==="hyperlink"?' TargetMode="External"':'')+'/>').join("")+'</Relationships>';
  function column(n) {
    let s="";
    for(n++;n;n=Math.floor((n-1)/26)) s=String.fromCharCode(65+(n-1)%26)+s;
    return s;
  }
  function workbook(rows) {
    const links=[],refs=[];
    const cols=rows[0].map((v,i)=>'<col min="'+(i+1)+'" max="'+(i+1)+'" width="'+
      Math.max(15,Math.min(48, String(v).length+6),i===0?22:0)+'" customWidth="1"/>').join("");
    const cells=rows.map((row,r)=>'<row r="'+(r+1)+'">'+row.map((v,c)=>{
      if(v==null || (typeof v==="number" && !Number.isFinite(v))) return "";
      const ref=column(c)+(r+1);
      if(typeof v==="object" && v.path) {
        links.push(["hyperlink",v.path]);
        refs.push('<hyperlink ref="'+ref+'" r:id="rId'+links.length+'"/>');
        v=v.path.split("/").pop();
      }
      return typeof v==="number" || typeof v==="boolean" ? '<c r="'+ref+'"><v>'+Number(v)+'</v></c>' :
        '<c r="'+ref+'" t="inlineStr"><is><t xml:space="preserve">'+xml(v)+'</t></is></c>';
    }).join("")+'</row>').join("");
    const entries=[
      ["[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'],
      ["_rels/.rels",relationships([["officeDocument","xl/workbook.xml"]])],
      ["xl/workbook.xml",'<workbook xmlns="'+sheet+'" xmlns:r="'+rel+'"><sheets><sheet name="Specimens" sheetId="1" r:id="rId1"/></sheets></workbook>'],
      ["xl/_rels/workbook.xml.rels",relationships([["worksheet","worksheets/sheet1.xml"]])],
      ["xl/worksheets/sheet1.xml",'<worksheet xmlns="'+sheet+'" xmlns:r="'+rel+'"><sheetViews><sheetView workbookViewId="0"><pane xSplit="1" ySplit="1" topLeftCell="B2" state="frozen"/></sheetView></sheetViews><cols>'+cols+'</cols><sheetData>'+cells+'</sheetData><autoFilter ref="A1:'+column(rows[0].length-1)+rows.length+'"/>'+(refs.length?'<hyperlinks>'+refs.join("")+'</hyperlinks>':'')+'</worksheet>']
    ];
    if(links.length) entries.push(["xl/worksheets/_rels/sheet1.xml.rels",relationships(links)]);
    return Projects.zip(entries.map(([name,s])=>[name,encode(s)]));
  }
  const headings=["Specimen","Lower (°C)","Upper (°C)","Paleointensity (μT)","2σ (μT)","B_Input (μT)","n",
    "NRM MAD (°)","NRM DANG (°)","CoRM MAD (°)","CoRM DANG (°)","β","FRAC","q","f","g","GAP_max","SCAT (1/0)","CAL"];
  function values(s,w) {
    return [s.name,w.lower,w.upper,w.field,Number.isFinite(w.sigma)?2*w.sigma:null,s.lab,w.n,
      w.R1mad_free,w.R1dang,w.R2mad_free,w.R2dang,w.beta,w.frac,w.q,w.f,w.g,w.gapMax,w.scat,w.cal];
  }
  function stems(names) {
    const used=new Set(["specimen summary.xlsx"]);
    return names.map(name=>{
      let base=Array.from(name.normalize().replace(/[<>:"/\\|?*#\x00-\x1f]/g,"_")).slice(0,70).join("").replace(/^[. ]+|[. ]+$/g,"")||"specimen";
      if(/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)/i.test(base)) base="_"+base;
      let stem=base,n=1;
      while(used.has(stem.toLowerCase())) stem=base+"_"+(++n);
      used.add(stem.toLowerCase());
      return stem;
    });
  }
  // One page containing the high-resolution JPEG. Offsets count bytes, not characters.
  async function pdf(jpeg,w,h,a4) {
    const parts=[],offsets=[];
    let size=0;
    function add(part) {
      const bytes=typeof part==="string"?encode(part):part;
      parts.push(bytes); size+=bytes.length;
    }
    function obj(s) { offsets.push(size); add(offsets.length+" 0 obj\n"+s+"\nendobj\n"); }
    const a=a4?210*72/25.4:w*72/300,b=a4?297*72/25.4:h*72/300;
    add("%PDF-1.4\n");
    obj("<< /Type /Catalog /Pages 2 0 R >>");
    obj("<< /Type /Pages /Kids [3 0 R] /Count 1 >>");
    obj("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 "+a+" "+b+"] /Resources << /XObject << /Im 4 0 R >> >> /Contents 5 0 R >>");
    offsets.push(size);
    add("4 0 obj\n<< /Type /XObject /Subtype /Image /Width "+w+" /Height "+h+" /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length "+jpeg.length+" >>\nstream\n");
    add(jpeg); add("\nendstream\nendobj\n");
    const commands="q "+a+" 0 0 "+b+" 0 0 cm /Im Do Q\n";
    obj("<< /Length "+commands.length+" >>\nstream\n"+commands+"endstream");
    const start=size;
    add("xref\n0 6\n0000000000 65535 f \n"+offsets.map(n=>String(n).padStart(10,"0")+" 00000 n \n").join("")+
      "trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"+start+"\n%%EOF\n");
    return new Uint8Array(await new Blob(parts).arrayBuffer());
  }
  function tiff(ctx,w,h) {
    const rgb=w*h*3, bytes=new Uint8Array(192+rgb), v=new DataView(bytes.buffer);
    const u16=(at,n)=>v.setUint16(at,n,true),u32=(at,n)=>v.setUint32(at,n,true);
    u16(0,0x4949); u16(2,42); u32(4,8);
    const fields=[[256,4,1,w],[257,4,1,h],[258,3,3,164],[259,3,1,1],[262,3,1,2],
      [273,4,1,192],[277,3,1,3],[278,4,1,h],[279,4,1,rgb],[282,5,1,172],[283,5,1,172],[296,3,1,2]];
    u16(8,fields.length);
    fields.forEach(([tag,type,count,val],i)=>{
      const p=10+i*12;
      u16(p,tag); u16(p+2,type); u32(p+4,count); u32(p+8,val);
    });
    for(const at of [164,166,168]) u16(at,8);
    u32(172,300); u32(176,1);
    const pixels=ctx.getImageData(0,0,w,h).data;
    for(let i=0,j=192;i<pixels.length;i+=4) {
      bytes[j++]=pixels[i]; bytes[j++]=pixels[i+1]; bytes[j++]=pixels[i+2];
    }
    return bytes;
  }
  function combined(panels) {
    // Five page units per mm. Match the desktop header positions and preserve
    // equal scales on the two orthogonal and two circular projections.
    const titles=["RESET plot","Moment vs. temperature",root.Zij.plotTitle(1),
      root.Zij.plotTitle(2),root.Polar.plotTitle(1),root.Polar.plotTitle(2)];
    const cells=panels.map((svg,i)=>{
      const col=i%2,row=Math.floor(i/2),center=295+col*495;
      const header=[50,555,1015][row],scale=[395/333,1.22,325/264][row];
      const x=center-[233.5,206,210][row]*scale;
      const y=[80-10*scale,785-207*scale,1100-75*scale][row];
      return '<g font-weight="bold"><text x="'+(35+495*col)+'" y="'+(header+9)+'" font-size="25">'+
        "ABCDEF"[i]+'</text><text x="'+center+'" y="'+(header+6)+'" text-anchor="middle" font-size="18.5">'+
        titles[i]+'</text></g><g transform="translate('+x+' '+y+') scale('+scale+')">'+
        svg.replace('<svg ','<svg width="420" height="370" ')+'</g>';
    });
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 1050 1485" font-family="Arial, sans-serif">'+
      '<rect width="100%" height="100%" fill="white"/>'+cells.join("")+'</svg>';
  }
  // Canvas encoders default to screen density. Supply the print density
  // without re-encoding any pixels or changing the individual plot exports.
  function printDensity(bytes,format) {
    const view=new DataView(bytes.buffer);
    if(format==="png") {
      let at=8;
      while(at+12<=bytes.length) {
        const type=view.getUint32(at+4);
        if(type===0x70485973 || type===0x49444154) { // pHYs or first IDAT
          const chunk=new Uint8Array(21),data=new DataView(chunk.buffer);
          data.setUint32(0,9);
          data.setUint32(4,0x70485973);
          data.setUint32(8,11811);
          data.setUint32(12,11811);
          chunk[16]=1;
          data.setUint32(17,root.DVKInput.crc32(chunk.subarray(4,17)));
          if(type===0x70485973) { bytes.set(chunk,at); return bytes; }
          const result=new Uint8Array(bytes.length+21);
          result.set(bytes.subarray(0,at)); result.set(chunk,at); result.set(bytes.subarray(at),at+21);
          return result;
        }
        at+=12+view.getUint32(at);
      }
    } else if(format==="jpeg") {
      if(view.getUint16(2)!==0xffe0 || view.getUint32(6)!==0x4a464946) {
        const result=new Uint8Array(bytes.length+18);
        result.set([255,216,255,224,0,16,74,70,73,70,0,1,1,1,1,44,1,44,0,0]);
        result.set(bytes.subarray(2),20);
        return result;
      }
      bytes[13]=1;
      view.setUint16(14,300);
      view.setUint16(16,300);
    }
    return bytes;
  }
  async function image(svg,format) {
    if(format==="svg") return encode(svg);
    const img=new Image(),canvas=document.createElement("canvas");
    const [,width,height]=svg.match(/viewBox="0 0 (\d+) (\d+)"/);
    const scale=Math.min(4,Math.floor(4096/Math.max(width,height)));
    const a4=svg.includes('width="210mm" height="297mm"');
    const w=canvas.width=a4?2480:+width*scale,h=canvas.height=a4?3508:+height*scale;
    try {
      const source=svg.replace('width="210mm" height="297mm"','');
      img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(source.replace("<svg ",'<svg width="'+w+'" height="'+h+'" '));
      await img.decode();
      const ctx=canvas.getContext("2d",{alpha:false});
      ctx.fillStyle="white";ctx.fillRect(0,0,w,h);ctx.drawImage(img,0,0,w,h);
      if(format==="tiff") return tiff(ctx,w,h);
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,format==="png"?"image/png":"image/jpeg",.97));
      if(!blob) throw Error("Could not encode the figure.");
      const bytes=new Uint8Array(await blob.arrayBuffer());
      if(format==="pdf") return pdf(bytes,w,h,a4);
      return a4?printDensity(bytes,format):bytes;
    } finally { canvas.width=canvas.height=0; }
  }
  // Stream files to the native ZIP writer so memory use is bounded by one panel.
  function archive(save) {
    const native=window.Android && typeof Android.zipPart==="function", entries=[];
    return {
      add(path,bytes) {
        if(!native) { entries.push([path,bytes]); return; }
        for(let pos=0;pos<bytes.length;pos+=196608) {
          const end=Math.min(pos+196608,bytes.length);
          let raw="";
          for(let i=pos;i<end;i+=8192) raw+=String.fromCharCode(...bytes.subarray(i,Math.min(end,i+8192)));
          if(!Android.zipPart(path,btoa(raw),pos===0,end===bytes.length)) throw Error("Could not stage the export. Check free space.");
        }
      },
      finish() {
        if(native) {
          if(!Android.finishZip()) throw Error("Could not finish the ZIP file.");
        } else save("DVK Figures.zip","application/zip",Projects.zip(entries));
      },
      cancel() { if(native) Android.cancelZip(); }
    };
  }
  root.Exports={workbook,headings,values,stems,combined,image,archive};
})(globalThis);
