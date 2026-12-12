// Tall red-glass atomizer with an open silver shell and integrated side nozzle.
export function ultraredModel(perfume, { element, prism }) {
  const root = document.createElement("div");
  root.className = "model ultrared-model";
  const width = perfume.width, height = perfume.height, top = perfume.top;
  const left = 70 - width / 2;
  const body = [[6,0],[94,0],[100,4],[100,96],[94,100],[6,100],[0,96],[0,4]];
  prism(root, body, left, top, width, height, perfume.depth, perfume.color, perfume.light);
  const shell = [[0,0],[64,0],[64,100],[0,100],[0,87],[9,87],[21,83],
    [26,76],[26,24],[21,17],[9,13],[0,13]];
  prism(root, shell, left - 1, top - 1, width + 2, height + 2, perfume.depth + 3,
    "#a4a8a9", "#f6f6f1");
  const inscription = element("ultrared-inscription", root);
  inscription.textContent = perfume.labelName || perfume.name;
  inscription.style.cssText = `left:${left + 6}px;top:${top + height * .3}px;transform:translateZ(${perfume.depth / 2 + .3}px) rotate(180deg)`;
  const nozzle = element("ultrared-nozzle", root);
  nozzle.style.cssText = `left:${left - 1}px;top:${top + 7}px;transform:translateZ(${perfume.depth / 2 + 2}px)`;
  const brand = element("ultrared-brand", root);
  brand.textContent = perfume.brand;
  brand.style.cssText = `left:${left + width * .7}px;top:${top + height * .12}px;transform:translateZ(${perfume.depth / 2 + .3}px)`;
  return root;
}
