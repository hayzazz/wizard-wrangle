// Robe colours. The wizard is drawn in blue; the others are made by recolouring the blue cloth (see js/gl.js).
// look = [hue 0..1, how much of the cloth's own hue variation to keep, saturation x, brightness x]
// alt = the same robe in another shade, worn by the second wizard when both picked the same one
export const ROBES = {
  blue: { name: 'Sapphire', swatch: '#3f78e8', look: null, alt: [0.625, 1, 0.62, 1.4] },
  red: { name: 'Ruby', swatch: '#e03a52', look: [0.99, -1.2, 1, 1], alt: [0.99, -1.2, 1, 0.6] },
  green: { name: 'Meadow', swatch: '#3fae4a', look: [0.36, 0.5, 0.95, 0.9], alt: [0.36, 0.5, 0.6, 1.35] },
  orange: { name: 'Ember', swatch: '#f0801f', look: [0.065, 0.3, 1.1, 1.15], alt: [0.065, 0.3, 1.1, 0.68] },
  purple: { name: 'Hush', swatch: '#8f45d8', look: [0.77, 0.5, 0.95, 1], alt: [0.77, 0.5, 0.55, 1.4] },
  teal: { name: 'Tide', swatch: '#1fb5a8', look: [0.485, 0.35, 1, 0.95], alt: [0.485, 0.35, 1, 0.58] },
  pink: { name: 'Blossom', swatch: '#f27ab8', look: [0.91, 0.3, 0.62, 1.3], alt: [0.91, 0.3, 0.95, 0.85] },
  gold: { name: 'Midas', swatch: '#f2c233', look: [0.125, 0.2, 1.05, 1.3], alt: [0.115, 0.2, 1.1, 0.75] },
  white: { name: 'Moonlight', swatch: '#e6ebf7', look: [0.62, 0.3, 0.14, 1.65], alt: [0.62, 0.3, 0.2, 1.05] },
  shadow: { name: 'Shadow', swatch: '#3a3350', look: [0.74, 0.4, 0.45, 0.48], alt: [0.74, 0.4, 0.3, 0.95] },
  rainbow: { name: 'Starlight', swatch: 'conic-gradient(#ff5b6e, #ffb13d, #fff06a, #5be37a, #4dc3ff, #a86bff, #ff5b6e)', look: [0, 0.6, 0.9, 1.15], alt: [0.5, 0.6, 0.9, 1.15], cycle: true },
};
export const FREE = ['blue', 'red'];
export const isRobe = id => typeof id === 'string' && Object.hasOwn(ROBES, id);

// the look to draw, or null for plain blue; T = seconds, for the robe that changes colour
export function lookOf(id, alt = false, T = 0) {
  const r = ROBES[id] || ROBES.blue, l = alt ? r.alt : r.look;
  return l && r.cycle ? [(l[0] + T * 0.12) % 1, l[1], l[2], l[3]] : l;
}

// the same sums as the shader in gl.js, for the small pictures in the menus
export function recolorPixels(px, look) {
  if (!look) return;
  for (let i = 0; i < px.length; i += 4) {
    if (!px[i + 3]) continue;
    const r = px[i] / 255, g = px[i + 1] / 255, b = px[i + 2] / 255;
    const max = Math.max(r, g, b), d = max - Math.min(r, g, b), s = max ? d / max : 0;
    if (!d) continue;
    let h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    h = ((h / 6) + 1) % 1;
    const c01 = v => Math.max(0, Math.min(1, v));
    const band = c01((h - 0.47) / 0.03) * c01((0.76 - h) / 0.03) * c01((s - 0.30) / 0.15);
    if (!band) continue;
    const H = (((look[0] + (h - 0.625) * look[1]) % 1) + 1) % 1, S = Math.min(1, s * look[2]), V = Math.min(1, max * look[3]);
    [1, 2 / 3, 1 / 3].forEach((o, k) => {
      const p = Math.abs(((H + o) % 1) * 6 - 3), n = V * (1 + (c01(p - 1) - 1) * S);
      px[i + k] = (px[i + k] / 255 * (1 - band) + n * band) * 255;
    });
  }
}
