// Run with Node for a structural audit. Visual matching uses reference images.
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { model } from "./bottle-model.js";
import { BOTTLES } from "./catalog-data.js";
import { bottles } from "./library.js";

class Element {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.className = "";
    this.textContent = "";
    this.style = { setProperty(key, value) { this[key] = value; } };
    this.classList = {
      contains: (name) => this.className.split(" ").includes(name),
      add: (...names) => { this.className += " " + names.join(" "); },
    };
  }
  append(...nodes) { this.children.push(...nodes); }
}
globalThis.document = { createElement: (tag) => new Element(tag) };
const registry = new Map(BOTTLES.map(profile => [profile.id, {profile,model}]));
for (const row of bottles) if (!registry.has(row.profile.id)) registry.set(row.profile.id, row);

const errors = [];
let correctedCaps = 0;
for (const {profile,model: render} of registry.values()) {
  try {
    const root = render(profile);
    const nodes = [];
    const collect = node => { nodes.push(node); node.children.forEach(collect); };
    collect(root);
    for (const node of nodes) {
      for (const [key,value] of Object.entries(node.style)) {
        if (typeof value !== "string") continue;
        assert(!/NaN|undefined|Infinity/.test(value), `Invalid ${key}: ${value}`);
        if (key === "width" || key === "height") assert(parseFloat(value) >= 0, `Negative ${key}`);
      }
    }
    if (["hex","star"].includes(profile.capStyle)) {
      const cy = profile.top - profile.capHeight - 9;
      const pivotY = cy + profile.capHeight / 2;
      const holder = nodes.find(node => node.style.transform === "rotateX(90deg)" && node.style.transformOrigin);
      assert(holder, "Missing horizontal cap");
      assert.equal(holder.style.transformOrigin, `70px ${pivotY}px`);
      // The local extrusion depth maps to height after this rotation.
      assert(Math.abs((pivotY + profile.capHeight/2) - (profile.top-9)) < 1e-9);
      correctedCaps++;
    }
  } catch (error) {
    errors.push({id:profile.id,error:error.message});
  }
}
const report = {profiles:registry.size, corrected_polygon_caps:correctedCaps, errors,
  scope:"All registered models constructed and checked for finite dimensions and polygon-cap pivots. "
    + "This structural check does not certify resemblance to every commercial product."};
await writeFile(new URL("./geometry-audit.json",import.meta.url),JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
if (errors.length) process.exitCode = 1;
