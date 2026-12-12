import { libraryModel } from './library-model.js';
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
