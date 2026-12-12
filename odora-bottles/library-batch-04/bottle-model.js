import { aqvaModel } from '../aqva-model.js';
// Additional library bottles. Legacy models keep their original renderer.
const outline = {
  'straight-glass':[[3,0],[97,0],[100,3],[100,97],[97,100],[3,100],[0,97],[0,3]],
  'soft-shoulders':[[25,0],[75,0],[86,3],[96,10],[100,20],[100,92],[94,100],[6,100],[0,92],[0,20],[4,10],[14,3]],
  asad:[[10,0],[90,0],[100,13],[97,72],[85,100],[15,100],[3,72],[0,13]],
  grenade:[[30,0],[70,0],[80,10],[95,22],[100,40],[97,72],[84,94],[70,100],[30,100],[16,94],[3,72],[0,40],[5,22],[20,10]],
  guilty:[[13,0],[87,0],[96,3],[100,12],[100,88],[96,97],[87,100],[13,100],[4,97],[0,88],[0,12],[4,3]],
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
        backgroundImage:'linear-gradient(var(--color),var(--light))',
        backgroundSize:`100% ${profile[profile.length-1][0]-profile[0][0]}px`,
        backgroundPosition:`0 ${-(y1-profile[0][0])}px`,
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

function libraryModel(p,{element,prism,cylinder,ellipse}) {
  if (p.form === 'aqva') return aqvaModel(p, {element,prism});
  const root=document.createElement('div');
  root.className=`model library-model finish-${p.finish} form-${p.form} cap-${p.capStyle}`;
  root.style.setProperty('--ink',p.ink);root.style.setProperty('--accent',p.accent);
  root.style.setProperty('--glass',p.color);root.style.setProperty('--glass-light',p.light);
  const {width:w,height:h,depth:d,top}=p;
  const body=element('library-body part',root);
  const isRound=roundForms.has(p.form)||['shouldered-cylinder','globe'].includes(p.form), radius=w/2;
  if(p.form==='globe') lathe(body,Array.from({length:21},(_,i)=>[top+h*i/20,Math.max(4,radius*Math.sin(Math.PI*i/20))]),p.color,p.light,element,32);
  else if(p.form==='shouldered-cylinder') lathe(body,[[top,w*.24],[top+h*.035,w*.34],[top+h*.11,w*.46],[top+h*.19,radius],[top+h*.94,radius],[top+h,w*.45]],p.color,p.light,element,32);
  else if(isRound) cylinder(body,70,top,radius,h,p.color,p.light);
  else if(p.form==='cone') lathe(body,[[top,4],[top+12,10],[top+h-18,44],[top+h,46]],p.color,p.light,element);
  else {
    let points=outline[p.form]||(['valentino','venice'].includes(p.form)?outline.flask:outline.rect);
    if(['oval','disc','drop'].includes(p.form)) points=ellipse();
    if(p.form==='drop') points=[[50,0],[63,11],[74,35],[91,63],[100,83],[92,96],[50,100],[8,96],[0,83],[9,63],[26,35],[37,11]];
    prism(body,points,70-w/2,top,w,h,d,p.color,p.light);
  }
  const capGroup=element('part library-cap',root), ch=p.capHeight, cy=top-ch-9, cr=p.capWidth/2;
  const cap=p.capStyle;
  if(cap!=='integrated' && cap!=='sail') cylinder(capGroup,70,top-10,Math.min(cap==='orb'?20:12,cr),11,cap==='orb'?'#a4aaac':p.accent,cap==='orb'?'#edf0ee':p.accent);
  if(cap==='crystal') {
    prism(capGroup,[[20,0],[80,0],[100,30],[95,72],[75,100],[25,100],[5,72],[0,30]],70-cr,cy,cr*2,ch,p.capDepth||d,p.cap,p.capLight);
  }
  else if(cap==='pedestal') {
    prism(capGroup,[[0,0],[100,0],[100,18],[77,30],[69,45],[69,87],[83,100],[17,100],[31,87],[31,45],[23,30],[0,18]],70-cr,cy,cr*2,ch,p.capDepth||d*.85,p.cap,p.capLight);
  }
  else if(cap==='round'||cap==='jewel'||cap==='loop') cylinder(capGroup,70,cy,cr,ch,p.cap,p.capLight);
  else if(cap==='orb') lathe(capGroup, Array.from({length:17},(_,i)=>[cy+ch*i/16,Math.max(.3,cr*Math.sin(Math.PI*i/16))]),p.cap,p.capLight,element);
  else if(cap==='spray') {cylinder(capGroup,70,top-24,11,22,p.cap,p.capLight);}
  else if(cap==='dome') lathe(capGroup,[...Array.from({length:13},(_,i)=>[cy+Math.min(cr,ch)*i/12,Math.max(.3,cr*Math.sqrt(1-(1-i/12)**2))]),[cy+ch,cr]],p.cap,p.capLight,element);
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
    Object.assign(mark.style,{left:'53px',top:`${p.ornamentTop ?? top+15}px`,transform:`translateZ(${faceZ+.3}px)`});
    const symbols={crest:'✥',medallion:'✥',horse:'♞',lion:'♌',leaf:'❧',sun:'☼',fern:'❧','double-g':'GG','v-mark':'V',star:'✦','star-window':'★',horseshoe:'∩',chain:'A',kajal:'✥',portrait:'',rope:'',coil:''};
    mark.textContent=symbols[ornament]||'';
  }
  return root;
}

const shapes = {
  square:[[12,0],[88,0],[100,10],[100,94],[94,100],[6,100],[0,94],[0,10]],
  bar:[[15,0],[85,0],[100,12],[100,88],[85,100],[15,100],[0,88],[0,12]],
  flask:[[30,0],[70,0],[76,9],[94,16],[100,30],[100,88],[87,100],[13,100],[0,88],[0,30],[6,16],[24,9]],
  taper:[[8,0],[92,0],[100,100],[0,100]],
  torso:[[39,0],[61,0],[65,8],[90,13],[100,30],[84,38],[77,55],[74,74],[86,100],[51,100],[50,91],[49,100],[14,100],[26,74],[23,55],[16,38],[0,30],[10,13],[35,8]],
  waist:[[37,0],[63,0],[69,9],[88,17],[90,31],[74,52],[72,65],[94,89],[89,100],[11,100],[6,89],[28,65],[26,52],[10,31],[12,17],[31,9]],
  gem:[[30,0],[70,0],[100,33],[92,78],[62,100],[26,95],[0,65],[4,26]],
  grenade:[[33,0],[67,0],[73,11],[91,20],[100,43],[94,80],[76,100],[24,100],[6,80],[0,43],[9,20],[27,11]],
  star:[[50,0],[61,35],[100,36],[70,59],[80,100],[50,75],[20,100],[30,59],[0,36],[39,35]],
  triangle:[[10,0],[100,83],[93,100],[10,100],[0,90],[0,10]],
  shoe:[[72,0],[92,0],[96,28],[89,46],[89,100],[84,100],[81,54],[67,72],[48,87],[26,99],[3,99],[0,93],[25,80],[44,61],[59,32]],
  bow:[[0,12],[12,0],[44,35],[56,35],[88,0],[100,12],[91,50],[100,88],[88,100],[56,65],[44,65],[12,100],[0,88],[9,50]],
  crest:[[38,0],[62,0],[69,10],[88,16],[100,36],[95,90],[80,100],[20,100],[5,90],[0,36],[12,16],[31,10]]
};
function element(className, parent) {
  const node = document.createElement('div');
  node.className = className;
  parent.append(node);
  return node;
}
// Extrude a closed silhouette, including its side walls, for a full rotation.
function prism(parent, points, x, y, width, height, depth, color, light) {
  const part = element('part', parent);
  part.style.setProperty('--color', color);
  part.style.setProperty('--light', light);
  for (const side of [1,-1]) {
    const face = element('surface', part);
    Object.assign(face.style,{left:`${x}px`,top:`${y}px`,width:`${width}px`,height:`${height}px`,clipPath:`polygon(${points.map(([px,py]) => `${side === 1 ? px : 100-px}% ${py}%`).join(',')})`,transform:`translateZ(${side*depth/2}px) rotateY(${side === 1 ? 0 : 180}deg)`});
  }
  points.forEach(([px,py], index) => {
    const next = points[(index+1)%points.length];
    const dx = (next[0]-px)*width/100;
    const dy = (next[1]-py)*height/100;
    const edge = element('edge',part);
    Object.assign(edge.style,{left:`${x+px*width/100}px`,top:`${y+py*height/100}px`,width:`${Math.hypot(dx,dy) + (parent.classList.contains("smooth-shoe") ? 0 : 0.4)}px`,height:`${depth}px`,transform:`translateZ(${-depth/2}px) rotateZ(${Math.atan2(dy,dx)}rad) rotateX(90deg)`});
  });
}
function cylinder(parent, x, y, radius, height, color, light) {
  const part = element('part',parent);
  part.style.setProperty('--color',color);
  part.style.setProperty('--light',light);
  for (let i=0;i<32;i++) {
    const face = element('cylinder-side',part);
    const width = 2*radius*Math.tan(Math.PI/32)+.4;
    Object.assign(face.style,{left:`${x-width/2}px`,top:`${y}px`,width:`${width}px`,height:`${height}px`,transform:`rotateY(${i*360/32}deg) translateZ(${radius}px)`,filter:`brightness(${.75+.25*Math.cos(i*Math.PI/16)})`});
  }
  for (const [position,rotation] of [[y,90],[y+height,-90]]) {
    const disc = element('disc',part);
    Object.assign(disc.style,{width:`${radius*2}px`,height:`${radius*2}px`,left:`${x-radius}px`,top:`${position-radius}px`,transform:`rotateX(${rotation}deg)`});
  }
}
function ellipse() {
  return Array.from({length:32},(_,i) => [50+50*Math.sin(i*Math.PI/16),50-50*Math.cos(i*Math.PI/16)]);
}
function shoeModel(root) {
  root.classList.add("smooth-shoe");
  // The blue upper and the metal heel are separate solids.
  const upper = [[72,0]];
  const curves = [
    [[85,0],[94,9],[94,26]],
    [[95,43],[85,49],[75,58]],
    [[61,70],[53,88],[38,96]],
    [[28,101],[7,102],[1,97]],
    [[-5,91],[16,88],[29,79]],
    [[46,65],[59,40],[65,23]],
    [[68,14],[69,5],[72,0]]
  ];
  for (const [control1, control2, end] of curves) {
    const start = upper[upper.length - 1];
    for (let sample = 1; sample <= 16; sample++) {
      const t = sample / 16;
      const u = 1 - t;
      upper.push([0, 1].map(axis =>
        u ** 3 * start[axis] + 3 * u ** 2 * t * control1[axis]
        + 3 * u * t ** 2 * control2[axis] + t ** 3 * end[axis]
      ));
    }
  }
  upper.pop(); // The closed silhouette already connects to its first point.
  const heel = [[78,0],[100,0],[84,18],[72,40],[66,67],[63,100],
    [52,100],[55,65],[58,34],[62,13]];
  prism(root,heel,95,85,26,117,13,'#a4772b','#f3d991');
  prism(root,upper,3,19,130,176,36,'#101a36','#22456c');
  const trim = element('shoe-trim',root);
  trim.textContent = 'CH';
  const opening = element('shoe-opening',root);
  opening.style.transform = 'translate3d(102px, 26px, 0) rotateX(72deg) rotateZ(-12deg)';
}
function labelContent(perfume, width, height) {
  const label = document.createElement('div');
  label.className = 'bottle-label fitted-label';
  label.style.width = `${width}px`;
  label.style.height = `${height}px`;
  const brand = document.createElement('span');
  const name = document.createElement('strong');
  brand.textContent = perfume.brand;
  name.textContent = perfume.labelName || perfume.name;
  if (perfume.id === 'le-labo-another-13' || perfume.id === 'santal-33') {
    brand.textContent = 'LE LABO';
    name.textContent = perfume.name.toUpperCase();
    label.classList.add('laboratory-label');
  }
  if (perfume.id === 'kilian-angels-share') {
    brand.textContent = 'KILIAN';
    label.classList.add('kilian-label');
  }
  if (perfume.brand === 'Tom Ford') {
    brand.textContent = 'TOM FORD';
    name.textContent = perfume.name.toUpperCase();
    label.classList.add('ford-label');
  }
  label.append(brand,name);
  return label;
}
function attachLabel(root, perfume, width, height, top, depth) {
  if (['shoe','star','torso','waist','bow'].includes(perfume.shape)) return;
  const curved = perfume.shape === 'round';
  const narrow = ['drop','gem','triangle','crest'].includes(perfume.shape);
  const labelWidth = narrow ? width * 0.43 : width * 0.7;
  const labelHeight = Math.min(59, height * 0.42);
  const labelTop = top + height * (perfume.labelPosition ?? (narrow ? 0.43 : 0.29));
  if (curved) {
    // Match the body's 32 tangent facets so the ink stays on the glass.
    const radius = 47;
    const step = Math.PI / 16;
    const stripWidth = 2 * radius * Math.tan(step / 2);
    const totalWidth = stripWidth * 9;
    for (let index = 0; index < 9; index++) {
      const theta = (index - 4) * step;
      const strip = element('label-strip',root);
      Object.assign(strip.style, {
        left: `${70 + Math.sin(theta) * (radius + 0.15) - stripWidth / 2}px`,
        top: `${labelTop}px`,
        width: `${stripWidth + 0.1}px`,
        height: `${labelHeight}px`,
        transform: `translateZ(${Math.cos(theta) * (radius + 0.15)}px) rotateY(${theta}rad)`
      });
      const label = labelContent(perfume,totalWidth,labelHeight);
      label.style.left = `${-index * stripWidth}px`;
      strip.append(label);
    }
    return;
  }
  const label = labelContent(perfume,labelWidth,labelHeight);
  if (narrow) label.classList.add('compact-label');
  Object.assign(label.style, {
    left: `${70 - labelWidth / 2}px`,
    top: `${labelTop}px`,
    transform: `translateZ(${depth / 2 + 0.15}px)`
  });
  root.append(label);
}
export function model(perfume) {
  if (perfume.renderer === "library-v1") return libraryModel(perfume,{element,prism,cylinder,ellipse});
  const root = document.createElement('div');
  root.className = `model ${perfume.detail}`;
  if (perfume.shape === 'shoe') {
    shoeModel(root);
    return root;
  }
  let width=100, height=142, depth=48, top=60;
  if (['tall','taper','thin'].includes(perfume.shape)) { width=76; height=156; top=46; }
  if (perfume.shape === 'thin') depth=16;
  if (['star','bow','shoe'].includes(perfume.shape)) {width=132;height=180;top=23;depth=32;}
  if (['disc','orb','apple'].includes(perfume.shape)) {width=122;height=126;top=76;}
  width = perfume.width ?? width;
  height = perfume.height ?? height;
  top = perfume.top ?? top;
  let points = shapes[perfume.shape] || shapes.square;
  if (['disc','oval','orb','apple'].includes(perfume.shape)) points=ellipse();
  if (perfume.shape === 'drop') points=[[47,0],[53,0],[58,36],[73,51],[92,70],[100,84],[88,97],[50,100],[12,97],[0,84],[8,70],[27,51],[42,36]];
  if (perfume.shape === 'round') {
    cylinder(root,70,60,47,142,perfume.color,perfume.light);
    depth=94;
  } else {
    prism(root,points,(140-width)/2,top,width,height,depth,perfume.color,perfume.light);
  }
  const hasCap = !['shoe','star','bow'].includes(perfume.shape);
  if (hasCap) {
    cylinder(root,70,top-10,12,12,perfume.cap,perfume.light);
    const capTop = Math.max(4,top-(perfume.capHeight ?? 44));
    if (perfume.capShape === 'round' || ['round','torso','waist','orb','apple','drop','flask','crest'].includes(perfume.shape)) {
      const radius = perfume.capRadius ?? (perfume.shape === 'apple' ? 54 : 27);
      cylinder(root,70,capTop,radius,top-capTop-9,perfume.cap,perfume.cap);
    } else {
      const capWidth = perfume.capWidth ?? (perfume.detail === 'crystal' ? 100 : 48);
      prism(root,perfume.detail === 'crystal' ? shapes.gem : shapes.square,70-capWidth/2,capTop,capWidth,top-capTop-9,34,perfume.cap,perfume.cap);
    }
  }
  attachLabel(root,perfume,width,height,top,depth);
  if (perfume.detail === 'roja-library') {
    for (const side of [1,-1]) for (const x of [53,70,87]) {
      const jewel = element('roja-cap-jewel',root);
      Object.assign(jewel.style,{left:`${x-5}px`,top:`${top-37}px`,transform:`translateZ(${side*17.2}px) rotateY(${side===1?0:180}deg)`});
    }
  }
  if (perfume.detail === 'giorgio-vip-library') element('vip-crest',root).textContent = 'G';
  if (['bow','ribbon'].includes(perfume.detail)) element('bow-decoration',root);
  if (perfume.detail === 'flowers') for(let i=0;i<3;i++) element('flower',root);
  if (perfume.detail === 'y') element('y-decoration',root).textContent='Y';
  if (perfume.detail === 'leaf') element('leaf-decoration',root);
  return root;
}
