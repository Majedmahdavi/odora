import { ultraredModel } from "../ultrared-model.js";
// Additional library bottles. Legacy models keep their original renderer.
const outline = {
  rect:[[5,0],[95,0],[100,5],[100,96],[95,100],[5,100],[0,96],[0,5]],
  wide:[[8,0],[92,0],[100,9],[100,93],[93,100],[7,100],[0,93],[0,9]],
  flask:[[30,0],[70,0],[78,7],[94,15],[100,25],[100,89],[91,100],[9,100],[0,89],[0,25],[6,15],[22,7]],
  faceted:[[15,0],[85,0],[100,15],[100,85],[85,100],[15,100],[0,85],[0,15]],
  issey:[[28,0],[72,0],[100,100],[0,100]],
  clive:[[28,0],[72,0],[80,8],[96,17],[100,28],[100,91],[91,100],[9,100],[0,91],[0,28],[4,17],[20,8]],
  xerjoff:[[32,0],[68,0],[72,9],[100,35],[93,77],[77,100],[23,100],[7,77],[0,35],[28,9]],
  'am-man':[[17,0],[83,0],[100,13],[100,95],[94,100],[6,100],[0,95],[0,13]],
  'am-woman':[[17,0],[83,0],[100,10],[100,93],[91,100],[9,100],[0,93],[0,10]],
  'boss-her':[[25,0],[75,0],[100,38],[85,100],[15,100],[0,38]],
  asymmetric:[[18,0],[78,5],[100,21],[94,97],[70,100],[0,94],[6,20]],
  kl:[[0,0],[71,0],[100,26],[100,100],[0,100]],
  waisted:[[7,0],[93,0],[88,22],[78,50],[82,73],[100,100],[0,100],[18,73],[22,50],[12,22]],
  wave:[[12,0],[76,0],[94,20],[88,44],[100,66],[83,100],[0,100],[15,72],[6,45],[23,20]],
  sail:[[50,0],[58,19],[73,37],[99,69],[100,89],[87,100],[0,100],[9,76],[27,40]],
};
const roundForms = new Set(['round','ysl','slender-round','can','capsule','oil']);

function lathe(root, profile, color, light, element, facets=24) {
  const group=element('part library-lathe',root);
  group.style.setProperty('--color',color); group.style.setProperty('--light',light);
  for(let j=0;j<profile.length-1;j++) {
    const [y1,r1]=profile[j], [y2,r2]=profile[j+1];
    const h=Math.hypot(y2-y1,r2-r1), tilt=Math.atan2(r2-r1,y2-y1);
    const w=2*Math.max(r1,r2)*Math.tan(Math.PI/facets)+.35;
    const a=(1-r1/Math.max(r1,r2))*50, b=(1-r2/Math.max(r1,r2))*50;
    for(let i=0;i<facets;i++) {
      const side=element('library-lathe-face',group);
      Object.assign(side.style,{left:`${70-w/2}px`,top:`${(y1+y2-h)/2}px`,width:`${w}px`,height:`${h+.1}px`,
        clipPath:`polygon(${a}% 0,${100-a}% 0,${100-b}% 100%,${b}% 100%)`,
        transform:`rotateY(${i*360/facets}deg) translateZ(${(r1+r2)/2}px) rotateX(${tilt}rad)`,
        filter:`brightness(${.78+.22*Math.cos(i*2*Math.PI/facets)})`});
    }
  }
  return group;
}

function labelNode(p,w,h,element) {
  const label=document.createElement('div'); label.className='library-label';
  Object.assign(label.style,{width:`${w}px`,height:`${h}px`});
  const brand=element('library-brand',label); brand.textContent=p.labelBrand||p.brand;
  const title=element('library-name',label); title.textContent=p.labelName||p.name;
  // Conservative type sizes fit the longest brand/name in the 200-profile set.
  let bs=Math.max(5.3,Math.min(7.6,w/(Math.min(brand.textContent.length,19)*.57)));
  let ts=Math.max(6.2,Math.min(10.5,w/(Math.min(title.textContent.length,15)*.57)));
  const lines=(text,size)=>Math.ceil(text.length/Math.max(1,Math.floor((w-8)/(size*.65))));
  for(let i=0;i<16 && lines(brand.textContent,bs)*bs*1.3+lines(title.textContent,ts)*ts*1.3+13>h;i++){bs*=.94;ts*=.94;}
  brand.style.fontSize=`${bs*.85}px`; title.style.fontSize=`${ts*.85}px`;
  return label;
}

export function libraryModel(p,{element,prism,cylinder,ellipse}) {
  if (p.form === "ultrared") return ultraredModel(p, {element, prism, cylinder});
  const root=document.createElement('div');
  root.className=`model library-model finish-${p.finish} form-${p.form} cap-${p.capStyle}`;
  root.style.setProperty('--ink',p.ink);root.style.setProperty('--accent',p.accent);
  root.style.setProperty('--glass',p.color);root.style.setProperty('--glass-light',p.light);
  const {width:w,height:h,depth:d,top}=p;
  const body=element('library-body part',root);
  const isRound=roundForms.has(p.form), radius=w/2;
  if(isRound) cylinder(body,70,top,radius,h,p.color,p.light);
  else if(p.form==='cone') lathe(body,[[top,4],[top+12,10],[top+h-18,44],[top+h,46]],p.color,p.light,element);
  else {
    let points=outline[p.form]||(['valentino','venice'].includes(p.form)?outline.flask:outline.rect);
    if(['oval','disc','drop'].includes(p.form)) points=ellipse();
    if(p.form==='drop') points=[[50,0],[63,11],[74,35],[91,63],[100,83],[92,96],[50,100],[8,96],[0,83],[9,63],[26,35],[37,11]];
    prism(body,points,70-w/2,top,w,h,d,p.color,p.light);
  }
  const capGroup=element('part library-cap',root), ch=p.capHeight, cy=top-ch-9, cr=p.capWidth/2;
  const cap=p.capStyle;
  if(cap!=='integrated' && cap!=='sail') cylinder(capGroup,70,top-10,Math.min(12,cr),11,p.accent,p.accent);
  if(cap==='round'||cap==='jewel'||cap==='loop') cylinder(capGroup,70,cy,cr,ch,p.cap,p.capLight);
  else if(cap==='spray') {cylinder(capGroup,70,top-24,11,22,p.cap,p.capLight);}
  else if(cap==='dome') lathe(capGroup,[[cy,1],[cy+ch*.12,cr*.45],[cy+ch*.35,cr*.8],[cy+ch*.65,cr],[cy+ch,cr]],p.cap,p.capLight,element);
  else if(cap==='hex'||cap==='star') {
    // Hexagonal/star-shaped caps retain their profile through a full rotation.
    const n=cap==='hex'?6:16;
    const prof=Array.from({length:n},(_,i)=>{const r=cap==='star'&&i%2?.62:1;return [50+50*r*Math.sin(i*2*Math.PI/n),50+50*r*Math.cos(i*2*Math.PI/n)];});
    const holder=element('part',capGroup);
    holder.style.transformOrigin=`70px ${cy+ch/2}px`;
    holder.style.transform='rotateX(90deg)';
    prism(holder,prof,70-cr,cy+ch/2-cr,cr*2,cr*2,ch,p.cap,p.capLight);
  } else if(cap==='amouage') {
    prism(capGroup,[[0,15],[20,0],[80,0],[100,15],[100,65],[70,65],[65,100],[35,100],[30,65],[0,65]],70-cr,cy,cr*2,ch,34,p.cap,p.capLight);
  } else if(cap==='crown') {
    cylinder(capGroup,70,cy+ch*.55,cr,ch*.45,p.cap,p.capLight);
    lathe(capGroup,[[cy+3,cr*.2],[cy+ch*.4,cr*.85],[cy+ch*.65,cr*.7]],p.cap,p.capLight,element,16);
    for(let i=0;i<8;i++) {const spike=element('library-crown-tip',capGroup);spike.style.cssText=`left:64px;top:${cy+5}px;height:${ch*.55}px;transform:rotateY(${i*45}deg) translateZ(${cr*.78}px);`;}
    cylinder(capGroup,70,cy,4,7,p.cap,p.capLight);
  } else if(cap==='minaret'||cap==='spire') {
    lathe(capGroup,[[cy,2],[cy+ch*.28,cr*.55],[cy+ch*.6,cr],[cy+ch,cr*.72]],p.cap,p.capLight,element);
  } else if(cap==='integrated') {
    if(isRound) cylinder(capGroup,70,top-ch,w/2,ch,p.cap,p.capLight);
    // Flat cassette and rubber flask atomizers have no protruding cap.
  } else if(cap==='sail') {
    prism(capGroup,[[10,100],[40,0],[70,15],[100,100]],57,top-23,26,24,22,p.cap,p.capLight);
  } else {
    let points=outline.rect;
    if(cap==='slant') points=[[0,24],[88,0],[100,76],[12,100]];
    if(cap==='zebra') points=[[0,100],[0,50],[18,30],[25,0],[36,25],[65,22],[100,50],[91,100]];
    prism(capGroup,points,70-cr,cy,cr*2,ch,p.capDepth||34,p.cap,p.capLight);
  }
  if(cap==='jewel') for(let i=0;i<8;i++) {
    const jewel=element('library-jewel',capGroup);
    jewel.style.cssText=`left:65px;top:${cy+5}px;transform:rotateY(${i*45}deg) translateZ(${cr+.2}px);background:${p.finish==='green-label'?'#15482a':'#24232c'};`;
  }
  if(cap==='loop') {const loop=element('library-loop',capGroup);loop.style.cssText=`left:53px;top:${cy-12}px;transform:translateZ(0);`;}
  const faceZ=isRound?radius:d/2;
  const labelWidth=p.labelWidth||Math.min(w*.77,88), labelHeight=p.labelHeight||Math.min(62,h*.46);
  const labelTop=top+h*(p.labelPosition??.38);
  if(isRound) {
    const step=Math.PI/16,strip=2*radius*Math.tan(step/2),count=9,total=strip*count;
    for(let i=0;i<count;i++) {
      const theta=(i-4)*step,s=element('library-label-strip',root);
      Object.assign(s.style,{left:`${70+Math.sin(theta)*(radius+.22)-strip/2}px`,top:`${labelTop}px`,width:`${strip+.08}px`,height:`${labelHeight}px`,transform:`translateZ(${Math.cos(theta)*(radius+.22)}px) rotateY(${theta}rad)`});
      const label=labelNode(p,total,labelHeight,element);label.style.left=`${-i*strip}px`;s.append(label);
    }
  } else {
    const label=labelNode(p,labelWidth,labelHeight,element);
    Object.assign(label.style,{left:`${70-labelWidth/2}px`,top:`${labelTop}px`,transform:`translateZ(${faceZ+.22}px)`});root.append(label);
  }
  const ornament=p.ornament;
  if(ornament) {
    const mark=element(`library-ornament ornament-${ornament}`,root);
    Object.assign(mark.style,{left:'53px',top:`${top+15}px`,transform:`translateZ(${faceZ+.3}px)`});
    const symbols={crest:'✥',medallion:'✥',horse:'♞',lion:'♌',leaf:'❧',sun:'☼',fern:'❧','double-g':'GG','v-mark':'V',star:'✦','star-window':'★',horseshoe:'∩',chain:'A',kajal:'✥',portrait:'',rope:'',coil:''};
    mark.textContent=symbols[ornament]||'';
  }
  return root;
}
