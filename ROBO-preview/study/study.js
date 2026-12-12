const byId = (id) => document.getElementById(id);
const userKey = "robo-pilot-id";
const user = localStorage.getItem(userKey) || crypto.randomUUID();
localStorage.setItem(userKey, user);
const status = byId("status");
const trials = byId("trials");
const concepts = {
  blue_color: "رنگ آبی", coolness_odor: "بوی خنک", low_pitch_sound: "صدای بم",
  powdery_odor: "بوی پودری", red_color: "رنگ قرمز", warmth_odor: "بوی گرم",
  yellow_color: "رنگ زرد", citrus_odor: "بوی مرکبات", green_color: "رنگ سبز",
  green_odor: "بوی سبز و گیاهی", purple_color: "رنگ بنفش", floral_odor: "بوی گل",
  high_pitch: "صدای زیر", fresh_odor: "بوی تازه", low_pitch: "صدای بم",
  woody_odor: "بوی چوب", loud_sound: "صدای بلند", intense_odor: "بوی قوی",
  soft_sound: "صدای ملایم", angular_shape: "شکل زاویه‌دار", spicy_odor: "بوی ادویه",
  round_shape: "شکل گرد", sweet_odor: "بوی شیرین", bright_color: "رنگ روشن",
  light_odor: "بوی سبک", dark_color: "رنگ تیره", heavy_odor: "بوی سنگین",
  cold_touch: "لمس سطح سرد", minty_odor: "بوی نعناع", warm_touch: "لمس سطح گرم",
  amber_odor: "بوی عنبری", fast_music: "موسیقی تند", energetic_odor: "بوی انرژی‌بخش",
  slow_music: "موسیقی آرام", calm_odor: "بوی آرامش‌بخش", sour_taste: "مزهٔ ترش",
  bitter_taste: "مزهٔ تلخ", sweet_taste: "مزهٔ شیرین", vanillic_odor: "بوی وانیل",
};

function element(tag, label) {
  const node = document.createElement(tag);
  if (label !== undefined) node.textContent = label;
  return node;
}

function notify(message, error = false) {
  status.textContent = message;
  status.classList.toggle("error", error);
}

async function api(path, data) {
  const response = await fetch(path, data ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
  } : {});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "ارتباط با پیش‌نمایش برقرار نشد.");
  return result;
}

function selectFrom(options, placeholder) {
  const select = element("select");
  if (placeholder) {
    select.append(new Option(placeholder, ""));
    select.required = true;
  }
  for (const [value, label] of options) select.append(new Option(label, value));
  return select;
}

function field(text, control) {
  const label = element("label", text);
  label.append(control);
  return label;
}

function scoreSelect() {
  return selectFrom(Array.from({ length: 11 }, (_, score) => [score, score.toLocaleString("fa")]), "انتخاب امتیاز");
}

function submitButton(text) {
  const button = element("button", text);
  button.type = "submit";
  return button;
}

function perform(target, action) {
  return async (event) => {
    event.preventDefault();
    target.disabled = true;
    try {
      await action();
    } catch (error) {
      notify(error.message, true);
      target.disabled = false;
    }
  };
}

let audio;
async function playTone(hz) {
  audio ??= new AudioContext();
  await audio.resume();
  const oscillator = audio.createOscillator();
  const envelope = audio.createGain();
  const start = audio.currentTime + 0.025;
  oscillator.frequency.value = hz;
  envelope.gain.setValueAtTime(0, start);
  envelope.gain.linearRampToValueAtTime(0.025, start + 0.03);
  envelope.gain.setValueAtTime(0.025, start + 0.67);
  envelope.gain.linearRampToValueAtTime(0, start + 0.7);
  oscillator.connect(envelope).connect(audio.destination);
  oscillator.start(start);
  oscillator.stop(start + 0.7);
  return performance.now() + 25;
}

function showItem(session, index) {
  trials.replaceChildren();
  const item = session.items[index];
  if (!item) {
    trials.append(element("p", "پاسخ‌ها ذخیره شدند."));
    byId("start").disabled = false;
    return;
  }
  const form = element("form");
  const score = scoreSelect();
  const submit = submitButton("ثبت و ادامه");
  form.append(
    element("p", `سؤال ${index + 1} از ${session.items.length}`),
    field(`«${concepts[item.concept_a]}» و «${concepts[item.concept_b]}» چقدر با هم جورند؟ (۰ تا ۱۰)`, score),
    submit,
  );
  form.addEventListener("submit", perform(submit, async () => {
    await api("/c3", { session: session.id, item: item.item_id, score: Number(score.value) });
    showItem(session, index + 1);
  }));
  trials.append(form);
}

function showTrial(session, accords, index) {
  trials.replaceChildren();
  const stimulus = session.stimuli[index];
  if (!stimulus) return showItem(session, 0);
  const form = element("form");
  const score = scoreSelect();
  const accord = selectFrom(Object.entries(accords), "انتخاب خانوادهٔ بویایی");
  const submit = submitButton("ثبت و ادامه");
  let started;
  trials.append(element("p", `محرک ${index + 1} از ${session.stimuli.length}`));
  if (stimulus.modality === "audio") {
    trials.append(element("p", "ابتدا صدای دستگاه را کم کن، سپس محرک را پخش کن."));
    const play = element("button", "پخش صدا");
    play.type = "button";
    submit.disabled = true;
    play.addEventListener("click", perform(play, async () => {
      started = await playTone(Number(stimulus.value_raw));
      submit.disabled = false;
      score.focus();
    }));
    trials.append(play);
  } else {
    const color = element("div");
    color.className = "swatch";
    color.setAttribute("role", "img");
    color.setAttribute("aria-label", "نمونهٔ رنگ");
    color.style.background = `hsl(${Number(stimulus.value_raw)} 70% 50%)`;
    trials.append(color);
    requestAnimationFrame(() => { started = performance.now(); });
  }
  form.append(field("این محرک چقدر حس یک بو را تداعی می‌کند؟ (۰ تا ۱۰)", score),
              field("بیشتر کدام خانوادهٔ بویایی را تداعی می‌کند؟", accord), submit);
  form.addEventListener("submit", perform(submit, async () => {
    const rt = Math.max(0, Math.round(performance.now() - (started ?? performance.now())));
    await api("/c2", { session: session.id, index, rt, score: Number(score.value), accord: accord.value });
    showTrial(session, accords, index + 1);
  }));
  trials.append(form);
}

function showRecommendations(result) {
  const region = byId("recommendations");
  const arm = result.arm === "profile" ? "مدل پروفایل" : "مدل پایهٔ محتوایی";
  region.replaceChildren(element("h3", `پیشنهادها با ${arm}`));
  if (result.unsupportedAvoidances.length) {
    region.append(element("p", `برای ${result.unsupportedAvoidances.length.toLocaleString("fa")} گزینهٔ پرهیز، وزن مرجع تعریف نشده است.`));
  }
  for (const row of result.shown) {
    const form = element("form");
    form.className = "recommendation";
    const outcome = selectFrom([["after_smell", "پس از بوییدن"], ["after_wear", "پس از استفاده"]], "مرحلهٔ ارزیابی");
    const score = scoreSelect();
    const submit = submitButton("ثبت بازخورد");
    const label = element("bdi", row.perfume);
    const title = element("p", `${row.rank.toLocaleString("fa")}. `);
    title.append(label);
    const fields = element("div");
    fields.className = "fields";
    fields.append(field("مرحله", outcome), field("تناسب پیشنهاد (۰ تا ۱۰)", score));
    const saved = element("p");
    saved.setAttribute("role", "status");
    form.append(title, fields, submit, saved);
    form.addEventListener("submit", perform(submit, async () => {
      await api("/feedback", { recommendation: result.id, impression: row.id, user,
        outcome: outcome.value, score: Number(score.value) });
      saved.textContent = "بازخورد ثبت شد.";
      form.reset();
      submit.disabled = false;
    }));
    region.append(form);
  }
}

async function init() {
  const instrument = await api("/instrument");
  const questions = new Map();
  for (const row of instrument.questions) {
    if (!questions.has(row.question_id)) questions.set(row.question_id, []);
    questions.get(row.question_id).push(row);
  }
  for (const [id, rows] of questions) {
    const select = selectFrom(rows.map((row) => [row.option_id, row.option_fa]),
                              id === "Q1_audio" || id === "Q2_color" ? "انتخاب پاسخ" : undefined);
    if (!select.required) select.prepend(new Option("بدون پاسخ", "", true, true));
    select.name = id;
    byId("questions").append(field(rows[0].question_fa, select));
  }
  for (const row of instrument.avoidances) {
    const input = element("input");
    input.type = "checkbox";
    input.name = "avoid";
    input.value = row.trauma_id;
    const label = field(row.checkbox_fa, input);
    label.prepend(input);
    byId("avoid").append(label);
  }
  const start = byId("start");
  start.addEventListener("click", perform(start, async () => {
    notify("");
    showTrial(await api("/session", { user }), instrument.accords, 0);
  }));
  start.disabled = false;
  const form = byId("profile");
  const recommend = byId("recommend");
  form.addEventListener("submit", perform(recommend, async () => {
    const data = new FormData(form);
    const answers = Object.fromEntries([...questions.keys()].filter((key) => data.get(key))
      .map((key) => [key, data.get(key)]));
    notify("پیشنهادها در حال محاسبه‌اند.");
    try {
      const result = await api("/recommend", { user, answers, avoid: data.getAll("avoid"),
        temp: Number(data.get("temp")), hours: Number(data.get("hours")) });
      showRecommendations(result);
      notify("");
    } finally {
      recommend.disabled = false;
    }
  }));
  recommend.disabled = false;
}

init().catch((error) => notify(error.message, true));
