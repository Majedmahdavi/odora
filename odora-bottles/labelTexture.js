// Draw each complete inscription once, then reuse it across curved label strips.
// This keeps glyphs and line breaks identical at every strip boundary.
export function renderLabelTextures(root) {
  for (const strip of root.querySelectorAll(".library-label-strip, .label-strip")) {
    if (strip.dataset.raised) continue;
    strip.style.transform += " translateZ(1px)";
    strip.dataset.raised = "true";
  }
  const textures = new Map();
  for (const label of root.querySelectorAll(".library-label, .bottle-label.fitted-label")) {
    const children = [...label.children];
    if (!children.length || label.dataset.textured) continue;
    const style = getComputedStyle(label);
    const width = label.clientWidth;
    const height = label.clientHeight;
    if (!width || !height) continue;
    const rows = children.map((child) => {
      const font = getComputedStyle(child);
      const text = font.textTransform === "uppercase" ? child.textContent.toUpperCase() : child.textContent;
      return { text, size: parseFloat(font.fontSize), family: font.fontFamily,
        weight: font.fontWeight, fontStyle: font.fontStyle, color: font.color, spacing: font.letterSpacing };
    });
    const paddingX = Math.max(parseFloat(style.paddingLeft), parseFloat(style.paddingRight));
    const paddingY = Math.max(parseFloat(style.paddingTop), parseFloat(style.paddingBottom));
    const gap = parseFloat(style.rowGap) || 3;
    const key = JSON.stringify([width, height, paddingX, paddingY, gap, style.textAlign, rows]);
    let source = textures.get(key);
    if (!source) {
      const canvas = document.createElement("canvas");
      canvas.width = Math.ceil(width * 4);
      canvas.height = Math.ceil(height * 4);
      const context = canvas.getContext("2d");
      context.scale(4, 4);
      const available = Math.max(1, width - paddingX * 2);
      const fontFor = (row, scale) => {
        context.font = `${row.fontStyle} ${row.weight} ${row.size * scale}px ${row.family}`;
        context.letterSpacing = row.spacing === "normal" ? "0px" : row.spacing;
      };
      const wrap = (text) => {
        const lines = [];
        let line = "";
        for (const word of text.trim().split(/\s+/)) {
          const trial = line ? `${line} ${word}` : word;
          if (line && context.measureText(trial).width > available) {
            lines.push(line);
            line = "";
          }
          for (const character of (line ? " " : "") + word) {
            if (line && context.measureText(line + character).width > available) {
              lines.push(line);
              line = "";
            }
            line += character;
          }
        }
        if (line) lines.push(line);
        return lines;
      };
      let scale = 1;
      let layout;
      let usedHeight;
      do {
        layout = rows.map((row) => {
          fontFor(row, scale);
          return { row, lines: wrap(row.text), lineHeight: row.size * scale * 1.3 };
        });
        usedHeight = layout.reduce((sum, row) => sum + row.lines.length * row.lineHeight, 0)
          + gap * (rows.length - 1);
        if (usedHeight <= height - paddingY * 2) break;
        scale *= 0.94;
      } while (scale > 0.1);
      context.textBaseline = "middle";
      context.textAlign = style.textAlign === "left" ? "left" : "center";
      let y = (height - usedHeight) / 2;
      for (const { row, lines, lineHeight } of layout) {
        fontFor(row, scale);
        context.fillStyle = row.color;
        for (const line of lines) {
          context.fillText(line, context.textAlign === "left" ? paddingX : width / 2, y + lineHeight / 2);
          y += lineHeight;
        }
        y += gap;
      }
      source = canvas.toDataURL();
      textures.set(key, source);
    }
    const image = document.createElement("img");
    image.src = source;
    image.alt = "";
    image.style.cssText = "position:absolute;inset:0;width:100%;height:100%;max-width:none;pointer-events:none";
    label.setAttribute("aria-label", rows.map((row) => row.text).join(" "));
    label.style.backfaceVisibility = "visible";
    label.replaceChildren(image);
    label.dataset.textured = "true";
  }
}
