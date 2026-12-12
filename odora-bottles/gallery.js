import { bottles } from "./library.js";

const words = Object.fromEntries(await Promise.all(
  ['fa', 'en'].map(async language => {
    const response = await fetch(`locales/${language}.json`);
    if (!response.ok) throw new Error(`Locale load failed: ${response.status}`);
    return [language, await response.json()];
  })
));
let language = new URLSearchParams(location.search).get('lang') === 'en' ? 'en' : 'fa';
let running = !matchMedia('(prefers-reduced-motion: reduce)').matches;
function t(key) {
  return words[language][key];
}
const gallery = document.querySelector('#gallery');
const search = document.querySelector('#search');
const gender = document.querySelector('#gender');
const dialog = document.querySelector('#detail');
const angle = document.querySelector('#angle');
const page = document.querySelector('#page');
const large = document.querySelector('#large');
const pageSize = 20;
const observer = new IntersectionObserver(entries => {
  for (const entry of entries) entry.target.classList.toggle('visible', entry.isIntersecting);
});
let filtered = [];
let detailModel;

function mount(stage, bottle) {
  const host = document.createElement('div');
  host.className = 'model-host';
  const shadow = host.attachShadow({ mode: 'open' });
  const link = document.createElement('link');
  link.rel = 'stylesheet';
  link.href = `./library-batch-${bottle.batch}/bottle-model.css`;
  const style = document.createElement('style');
  style.textContent = `
    * { box-sizing: border-box; }
    .model { scale: var(--gallery-scale); direction: ltr; animation-play-state: var(--gallery-motion, paused); }
    @media (prefers-reduced-motion: reduce) { .model { animation: none; } }
  `;
  const model = bottle.model(bottle.profile);
  shadow.append(link, style, model);
  stage.replaceChildren(host);
  return model;
}

function renderPage() {
  observer.disconnect();
  gallery.replaceChildren();
  const start = Number(page.value);
  for (const bottle of filtered.slice(start, start + pageSize)) {
    const { profile } = bottle;
    const card = document.createElement('button');
    card.className = 'card';
    card.type = 'button';
    const stage = document.createElement('div');
    stage.className = 'stage';
    stage.setAttribute('aria-hidden', 'true');
    mount(stage, bottle);
    const title = document.createElement('h2');
    title.dir = 'ltr';
    title.textContent = profile.name;
    const brand = document.createElement('p');
    brand.dir = 'ltr';
    brand.textContent = profile.brand;
    card.append(stage, title, brand);
    gallery.append(card);
    observer.observe(card);
    card.onclick = () => {
      detailModel = mount(large, bottle);
      document.querySelector('#name').textContent = profile.name;
      document.querySelector('#brand').textContent = profile.brand;
      angle.value = 0;
      angle.oninput();
      dialog.showModal();
    };
  }
}

function filter(start = 0) {
  const query=search.value.trim().toLocaleLowerCase();
  filtered = bottles.filter(({ profile }) =>
    (gender.value === 'all' || profile.gender === gender.value) &&
    `${profile.name} ${profile.brand}`.toLocaleLowerCase().includes(query)
  );
  const count = filtered.length;
  page.replaceChildren();
  for (let offset = 0; offset < count; offset += pageSize) {
    const label = `${(offset + 1).toLocaleString(language)}–${Math.min(offset + pageSize, count).toLocaleString(language)}`;
    page.add(new Option(label, offset));
  }
  page.value = String(start);
  page.disabled = count <= pageSize;
  document.querySelector('#count').textContent=`${count.toLocaleString(language)} ${t('count')}`;
  document.querySelector('#empty').hidden=count>0;
  renderPage();
}
function updateMotion() {
  document.querySelector('#motion').textContent=t(running ? 'pause' : 'play');
  document.querySelector('#motion').setAttribute('aria-pressed',String(running));
  document.body.classList.toggle('running',running);
}
function translate() {
  document.documentElement.lang=language;
  document.documentElement.dir=language==='fa'?'rtl':'ltr';
  document.querySelectorAll('[data-t]').forEach(node=>{node.textContent=t(node.dataset.t);});
  search.placeholder=t('search');search.setAttribute('aria-label',t('search'));
  gender.setAttribute('aria-label',t('all'));
  document.querySelector('#language').textContent=language==='fa'?'EN':'فا';
  document.title = `Odora — ${t('title')}`;
  updateMotion();
  filter(Number(page.value));
}
search.oninput=() => filter();
gender.onchange=() => filter();
page.onchange=renderPage;
document.querySelector('#language').onclick=()=>{language=language==='fa'?'en':'fa';translate();};
document.querySelector('#motion').onclick=()=>{running=!running;updateMotion();};
document.querySelector('#close').onclick=()=>dialog.close();
angle.oninput=()=>{detailModel.style.transform=`rotateX(-8deg) rotateY(${angle.value}deg)`;};
translate();
