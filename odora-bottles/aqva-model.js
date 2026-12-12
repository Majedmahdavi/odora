// Aqva's flattened pebble silhouette: the silver closure follows the body arc.
export function aqvaModel(p, { element }) {
  const root = document.createElement('div');
  root.className = 'model aqva-model';
  const { width: w, height: h, depth: d, top } = p;
  // A closed ellipsoid, rather than a flat extruded disc, stays pebble-shaped
  // from the side. Each latitude band includes the exact closure seam.
  const seam = Math.acos(.26);
  const rings = [...new Set([.001,...Array.from({length:23},(_,i)=>(i+1)*Math.PI/24),seam,Math.PI-.001])].sort((a,b)=>a-b);
  const point=(latitude,longitude)=>[w/2*Math.sin(latitude)*Math.sin(longitude),-h/2*Math.cos(latitude),d/2*Math.sin(latitude)*Math.cos(longitude)];
  const sub=(a,b)=>a.map((x,i)=>x-b[i]);
  const norm=a=>Math.hypot(...a);
  for(let j=0;j<rings.length-1;j++) for(let i=0;i<48;i++) {
    const a=i*Math.PI/24,b=(i+1)*Math.PI/24;
    const p1=point(rings[j],a),p2=point(rings[j],b),p3=point(rings[j+1],a),p4=point(rings[j+1],b);
    const m1=p1.map((x,k)=>(x+p2[k])/2),m2=p3.map((x,k)=>(x+p4[k])/2);
    const edge=sub(p2,p1),down=sub(m2,m1),tw=norm(edge),bw=norm(sub(p4,p3)),height=norm(down),width=Math.max(tw,bw);
    const u=edge.map(x=>x/tw),v=down.map(x=>x/height),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    const origin=m1.map((x,k)=>x-u[k]*width/2);
    const face=element('aqva-facet',root),silver=rings[j+1]<=seam+1e-8;
    const brightness=.72+.28*Math.cos((a+b)/2-.5);
    Object.assign(face.style,{position:'absolute',left:'0',top:'0',width:`${width+.65}px`,height:`${height+.65}px`,transformOrigin:'0 0',backfaceVisibility:'hidden',
      clipPath:`polygon(${50*(1-tw/width)}% 0,${50*(1+tw/width)}% 0,${50*(1+bw/width)}% 100%,${50*(1-bw/width)}% 100%)`,
      background:silver?'linear-gradient(110deg,#b2bdc4,#f0f3f5)':'#087c77',filter:`brightness(${brightness})`,
      transform:`matrix3d(${[...u,0,...v,0,...n,0,origin[0]+70,origin[1]+top+h/2,origin[2],1].join(',')})`});
  }
  const label = element('library-label', root);
  Object.assign(label.style, {left:`${70-w*.39}px`,top:`${top+h*.4}px`,
    width:`${w*.78}px`,height:`${h*.34}px`,transform:`translateZ(${d/2+1}px)`,
    color:'#d5d9d0',background:'transparent',border:'none',padding:'0',transformStyle:'flat'});
  const brand = element('library-brand',label);
  brand.textContent = 'BVLGARI';
  Object.assign(brand.style,{fontSize:'10px',letterSpacing:'2px',fontFamily:'Georgia,serif'});
  const title = element('library-name',label);
  title.textContent = 'AQVA POUR HOMME';
  Object.assign(title.style,{fontSize:'9px',letterSpacing:'1.4px',marginTop:'15px',fontFamily:'Georgia,serif'});
  return root;
}
