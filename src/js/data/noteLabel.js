import { t, getLang } from "../i18n/index.js";
import { NOTE_NAMES } from "./noteNames.js";

/**
 * Display name for a note slug, in the current language.
 *
 * The 100 curated perfumes keep their note names in the `notes` section of
 * fa.json / en.json (the project convention). The imported library adds ~530
 * more ingredients — far too many to carry in the UI locale files — so those
 * live in the generated `noteNames.js` as [fa, en] pairs.
 *
 * Order: locale file first (so a hand-tuned translation always wins), then
 * the library lexicon, then the raw slug.
 */
export function noteName(slug) {
  const fromLocale = t(`notes.${slug}`, "");
  if (fromLocale) return fromLocale;
  const pair = NOTE_NAMES[slug];
  if (pair) return getLang() === "fa" ? pair[0] : pair[1];
  return slug.replace(/-/g, " ");
}
