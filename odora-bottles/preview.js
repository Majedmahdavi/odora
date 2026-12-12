const locales = {
  fa: { study: 'مطالعهٔ بطری · نمونهٔ اول', description: 'شیشهٔ تیره، بدنهٔ استوانه‌ای و درپوش شیاردار. برای بررسی همهٔ زوایا، بطری را بچرخانید.', note: 'نمونهٔ هندسی اولیه بر اساس ظاهر Eau de Parfum؛ جزئیات شیشه و نوشته‌ها هنوز نیاز به تطبیق دقیق دارند.', reference: 'مشاهدهٔ مرجع تصویری', angle: 'زاویهٔ چرخش', play: 'شروع چرخش', pause: 'توقف چرخش' },
  en: { study: 'Bottle study · First sample', description: 'Dark glass, a cylindrical body and a ridged cap. Rotate the bottle to inspect every angle.', note: 'Initial geometric study based on Eau de Parfum. Glass details and lettering still require precise reference matching.', reference: 'View image reference', angle: 'Rotation angle', play: 'Start rotation', pause: 'Pause rotation' }
};
let language = 'fa';
let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches;
let angle = 0;
let previousTime;
const bottle = document.querySelector('#bottle');
const slider = document.querySelector('#angle');
const motion = document.querySelector('#motion');
for (const part of [{name:'body', radius:80}, {name:'cap', radius:56}]) {
  for (let index = 0; index < 64; index++) {
    const face = document.createElement('div');
    face.className = `facet ${part.name}`;
    const width = 2 * part.radius * Math.tan(Math.PI / 64) + 0.4;
    face.style.width = `${width}px`;
    face.style.marginLeft = `${-width / 2}px`;
    face.style.transform = `rotateY(${index * 360 / 64}deg) translateZ(${part.radius}px)`;
    face.style.filter = `brightness(${0.65 + 0.35 * Math.cos(index * Math.PI / 32)})`;
    bottle.append(face);
  }
}
bottle.insertAdjacentHTML('beforeend', '<div class="lid"></div><div class="label">SAUVAGE<small>EAU DE PARFUM</small><em>Dior</em></div>');
function renderText() {
  document.documentElement.lang = language;
  document.documentElement.dir = language === 'fa' ? 'rtl' : 'ltr';
  document.querySelectorAll('[data-text]').forEach(element => { element.textContent = locales[language][element.dataset.text]; });
  motion.textContent = locales[language][playing ? 'pause' : 'play'];
  motion.setAttribute('aria-pressed', String(playing));
  document.querySelector('#language').textContent = language === 'fa' ? 'EN' : 'فا';
}
motion.onclick = () => { playing = !playing; renderText(); };
slider.oninput = () => { playing = false; angle = Number(slider.value); renderText(); };
document.querySelector('#language').onclick = () => { language = language === 'fa' ? 'en' : 'fa'; renderText(); };
function frame(time) {
  const elapsed = previousTime === undefined ? 0 : Math.min(time - previousTime, 50);
  previousTime = time;
  if (playing) { angle = (angle + elapsed * 0.012) % 360; slider.value = angle; }
  bottle.style.transform = `rotateX(-8deg) rotateY(${angle}deg)`;
  requestAnimationFrame(frame);
}
renderText();
requestAnimationFrame(frame);
