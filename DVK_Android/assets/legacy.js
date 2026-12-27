// Read the first worksheet of an unencrypted Excel 97–2003 measurement table.
// Ignore formatting and macros. Formulas must have cached numeric values.
(function(root) {
  "use strict";
  const invalid=()=>{throw Error("Cannot read this XLS table. Save it as XLSX or CSV.");};
  const view=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
  function stream(bytes) {
    const d=view(bytes),u16=p=>d.getUint16(p,true),u32=p=>d.getUint32(p,true);
    if(u32(0)!==0xe011cfd0 || u32(4)!==0xe11ab1a1 || ![9,12].includes(u16(30)) || u16(32)!==6) invalid();
    const size=2**u16(30),count=Math.floor(bytes.length/size)-1;
    const block=i=>{if(i>=count || !Number.isInteger(i) || i<0) invalid();return (i+1)*size;};
    const sectors=[];
    for(let i=0;i<109;i++) sectors.push(u32(76+4*i));
    let next=u32(68);
    for(let i=0;i<u32(72);i++) {
      if(i>=count) invalid();
      const offset=block(next);
      for(let p=offset;p<offset+size-4;p+=4) sectors.push(u32(p));
      next=u32(offset+size-4);
    }
    const fat=i=>u32(block(sectors[Math.floor(4*i/size)])+(4*i)%size);
    function chain(start,length,mini) {
      if(length>bytes.length) invalid();
      const width=mini?64:size,seen=new Set(),out=new Uint8Array(length);
      let used=0;
      for(let i=start;i!==0xfffffffe && used<length;i=mini?mini.map.getUint32(4*i,true):fat(i)) {
        if(seen.has(i)) invalid();
        seen.add(i);
        const src=mini?mini.data:bytes,offset=mini?i*width:block(i);
        if(offset+width>src.length) invalid();
        const n=Math.min(width,length-used);
        out.set(src.subarray(offset,offset+n),used);used+=n;
      }
      return out.subarray(0,used);
    }
    const directory=chain(u32(48),bytes.length),dir=view(directory);
    const utf16=new TextDecoder("utf-16le");
    for(let p=0;p+128<=directory.length;p+=128) {
      if(directory[p+66]!==2) continue;
      const length=dir.getUint16(p+64,true);
      if(length<2 || length>64) continue;
      const name=utf16.decode(directory.subarray(p,p+length-2));
      if(!/^(Workbook|Book)$/i.test(name)) continue;
      const start=dir.getUint32(p+116,true),n=dir.getUint32(p+120,true);
      if(n>=u32(56)) return chain(start,n);
      const data=chain(dir.getUint32(116,true),dir.getUint32(120,true));
      return chain(start,n,{data,map:view(chain(u32(60),u32(64)*size))});
    }
    invalid();
  }
  function read(bytes) {
    const b=stream(bytes),d=view(b),u16=p=>d.getUint16(p,true),u32=p=>d.getUint32(p,true);
    let sheet=null;
    const strings=[],rows=new Map();
    function stringTable(at,end) {
      const n=u32(at+4); at+=8;
      if(n>Math.min(1000000,b.length/3)) invalid();
      function advance() {
        if(u16(end)!==0x3c) invalid();
        at=end+4;end=at+u16(end+2);
        if(at>=end || end>b.length) invalid();
      }
      function byte(){if(at===end) advance();return b[at++];}
      const word=()=>byte()+256*byte();
      for(let i=0;i<n;i++) {
        const len=word(),flags=byte(),runs=flags&8?word():0,ext=flags&4?word()+65536*word():0;
        let wide=flags&1,text="";
        for(let j=0;j<len;j++) {
          if(at===end) {advance();wide=byte()&1;}
          text+=String.fromCharCode(wide?word():byte());
        }
        if(ext>b.length) invalid();
        for(let j=0;j<runs*4+ext;j++) byte();
        strings.push(text);
      }
    }
    function rk(p) {
      const raw=u32(p);
      const f=new DataView(new ArrayBuffer(8)); f.setUint32(4,raw&~3,true);
      return (raw&2?raw>>2:f.getFloat64(0,true))/(raw&1?100:1);
    }
    for(let p=0;p+4<=b.length;) {
      const id=u16(p),len=u16(p+2);p+=4;
      if(p+len>b.length || id===0x2f) invalid();
      if(id===0x85 && b[p+5]===0 && sheet===null) sheet=u32(p);
      if(id===0xfc) stringTable(p,p+len);
      if(id===0x0a) break;
      p+=len;
    }
    if(sheet===null || sheet>=b.length) invalid();
    for(let p=sheet;p+4<=b.length;) {
      const id=u16(p),len=u16(p+2);p+=4;
      if(id===0x0a) break;
      if(p+len>b.length) invalid();
      if([0xfd,0x203,0x27e,0xbd,6,0x205].includes(id)) {
        const r=u16(p),c=u16(p+2);
        if(c>255) invalid();
        if(!rows.has(r)) rows.set(r,[]);
        const row=rows.get(r);
        if(id===0xfd) row[c]=strings[u32(p+6)];
        else if(id===0x27e) row[c]=String(rk(p+6));
        else if(id===0xbd) {
          if(len>1542) invalid();
          for(let q=4;q+6<=len-2;q+=6) row[c+(q-4)/6]=String(rk(p+q+2));
        } else if(id===0x205) row[c]=String(b[p+6]);
        else {
          if(id===6 && u16(p+12)===65535) invalid();
          row[c]=String(d.getFloat64(p+6,true));
        }
      }
      p+=len;
    }
    return [...rows.keys()].sort((a,b)=>a-b).map(i=>rows.get(i));
  }
  root.LegacyTable={read};
})(globalThis);
