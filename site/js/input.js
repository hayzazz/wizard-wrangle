// Keyboard, controller and touch. read() returns the movement vector plus any buttons pressed since last time.

export const ACTIONS = [
  ['up', 'Move up'], ['down', 'Move down'], ['left', 'Move left'], ['right', 'Move right'],
  ['F', 'Fire orb'], ['I', 'Ice orb'], ['L', 'Lightning orb'], ['C', 'Cast'], ['menu', 'Menu'],
];
const DIRS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
// Controller numbers are the browser's "standard" layout: 0-3 = bottom, right, left, top button. Fire, ice and
// lightning sit on Xbox's red, blue and yellow buttons. The left stick always moves.
export const DEFAULT_BINDS = {
  keys: { up: 'KeyW', down: 'KeyS', left: 'KeyA', right: 'KeyD', F: 'KeyJ', I: 'KeyK', L: 'KeyL', C: 'Space', menu: 'Escape' },
  pad: { up: 12, down: 13, left: 14, right: 15, F: 1, I: 2, L: 3, C: 0, menu: 9 },
};
// these also work, unless the player has given them another job
const SPARE_KEYS = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right', Digit1: 'F', Digit2: 'I', Digit3: 'L', Enter: 'C', Escape: 'menu', KeyP: 'menu' };
const SPARE_PAD = { 7: 'C' };

export function cleanBinds(saved) {
  const out = { keys: { ...DEFAULT_BINDS.keys }, pad: { ...DEFAULT_BINDS.pad } };
  for (const [id] of ACTIONS) {
    if (typeof saved?.keys?.[id] === 'string') out.keys[id] = saved.keys[id];
    if (Number.isInteger(saved?.pad?.[id])) out.pad[id] = saved.pad[id];
  }
  return out;
}

// give an action a new key or button; whatever had it before takes the old one, so nothing is left without
export function rebind(map, action, value) {
  const other = Object.keys(map).find(a => a !== action && map[a] === value);
  if (other) map[other] = map[action];
  map[action] = value;
}

const KEY_NAMES = { Space: 'Space', Escape: 'Esc', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', ShiftLeft: 'L Shift', ShiftRight: 'R Shift',
  ControlLeft: 'L Ctrl', ControlRight: 'R Ctrl', AltLeft: 'L Alt', AltRight: 'R Alt', Backquote: '`', Minus: '-', Equal: '=', BracketLeft: '[', BracketRight: ']',
  Backslash: '\\', Semicolon: ';', Quote: '\'', Comma: ',', Period: '.', Slash: '/' };
export const keyName = code => KEY_NAMES[code] || code.replace(/^Key|^Digit/, '').replace(/^Numpad/, 'Num ');
const PAD_NAMES = {
  xbox: ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menu', 'L3', 'R3', 'D-pad ↑', 'D-pad ↓', 'D-pad ←', 'D-pad →', 'Guide'],
  ps: ['✕', '○', '□', '△', 'L1', 'R1', 'L2', 'R2', 'Create', 'Options', 'L3', 'R3', 'D-pad ↑', 'D-pad ↓', 'D-pad ←', 'D-pad →', 'PS', 'Touchpad'],
};
export const padName = (n, kind = 'xbox') => PAD_NAMES[kind][n] || 'Button ' + (n + 1);

export class Input {
  constructor({ zone, base, knob, buttons }, binds) {
    this.binds = binds;
    this.held = new Map();         // key code -> direction
    this.presses = [];
    this.stick = { x: 0, y: 0, id: null };
    this.enabled = false;
    this.onEscape = () => {};
    this.onMenu = () => {};        // controller in a menu: 'up' | 'down' | 'left' | 'right' | 'ok' | 'back'
    this.onDevice = () => {};
    this.device = null;            // 'touch' | 'keys' | 'pad', whichever was used last
    this.padKind = 'xbox';
    this.pad = { x: 0, y: 0, down: [], index: -1 };
    this.repeat = { dir: null, at: 0 };
    this.capture = null;           // { kind: 'keys' | 'pad', done(value or null) } while choosing a new button

    addEventListener('keydown', e => {
      if (this.capture) {
        e.preventDefault(); e.stopImmediatePropagation();
        if (e.repeat) return;
        if (e.code === 'Escape') this.finishCapture(null);
        else if (this.capture.kind === 'keys' && e.code) this.finishCapture(e.code);
        return;
      }
      const act = this.actionOf(e.code);
      if (act === 'menu' && !(e.target.tagName === 'INPUT' && e.code !== 'Escape')) { if (!e.repeat) this.onEscape(); return; }
      if (!this.enabled || e.ctrlKey && !/^Control/.test(e.code) || e.metaKey || e.altKey && !/^Alt/.test(e.code) || e.target.tagName === 'INPUT') return;
      if (!act) return;
      e.preventDefault();
      this.use('keys');
      if (DIRS[act]) this.held.set(e.code, act);
      else if (!e.repeat) this.press(act);
    }, true);
    addEventListener('keyup', e => this.held.delete(e.code));
    addEventListener('blur', () => this.release());
    addEventListener('pointerdown', e => { if (e.pointerType === 'touch') this.use('touch'); }, true);
    addEventListener('gamepaddisconnected', e => {
      if (e.gamepad.index !== this.pad.index) return;
      this.pad = { x: 0, y: 0, down: [], index: -1 };
      if (this.capture?.kind === 'pad') this.finishCapture(null);
      if (this.device === 'pad' && this.enabled) this.onEscape();       // batteries: open the menu rather than stand still
    });

    for (const b of buttons) {
      b.addEventListener('pointerdown', e => {
        e.preventDefault();
        if (!this.enabled) return;
        this.press(b.dataset.press);
        b.classList.add('down');
        navigator.vibrate?.(8);
      });
      for (const ev of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(ev, () => b.classList.remove('down'));
    }

    // floating joystick: it appears wherever the thumb lands inside the zone
    const R = 60;
    let origin = null;
    const place = (el, x, y) => { el.style.left = x + 'px'; el.style.top = y + 'px'; };
    zone.addEventListener('pointerdown', e => {
      e.preventDefault();
      if (!this.enabled || this.stick.id !== null) return;
      this.stick.id = e.pointerId;
      zone.setPointerCapture?.(e.pointerId);
      origin = { x: e.clientX, y: e.clientY };
      const r = zone.getBoundingClientRect();
      base.classList.add('live');
      place(base, origin.x - r.left, origin.y - r.top);
      place(knob, R, R);
    });
    zone.addEventListener('pointermove', e => {
      if (e.pointerId !== this.stick.id) return;
      let dx = e.clientX - origin.x, dy = e.clientY - origin.y;
      const d = Math.hypot(dx, dy);
      if (d > R) {                     // drag the base along behind a far-travelling thumb
        origin.x += dx * (1 - R / d); origin.y += dy * (1 - R / d);
        dx *= R / d; dy *= R / d;
        const r = zone.getBoundingClientRect();
        place(base, origin.x - r.left, origin.y - r.top);
      }
      this.stick.x = dx / R; this.stick.y = dy / R;
      place(knob, R + dx, R + dy);
    });
    const end = e => {
      if (e.pointerId !== this.stick.id) return;
      this.stick = { x: 0, y: 0, id: null };
      base.classList.remove('live');
      base.style.left = base.style.top = '';
      knob.style.left = knob.style.top = '';
    };
    zone.addEventListener('pointerup', end);
    zone.addEventListener('pointercancel', end);
    zone.addEventListener('lostpointercapture', end);
    this.endStick = () => end({ pointerId: this.stick.id });
    for (const el of [zone, ...buttons]) el.addEventListener('contextmenu', e => e.preventDefault());
  }

  use(device) {
    if (this.device === device) return;
    this.device = device;
    this.onDevice(device);
  }

  actionOf(code) {
    const { keys } = this.binds;
    return Object.keys(keys).find(a => keys[a] === code) || SPARE_KEYS[code];
  }

  padActionOf(n) {
    const { pad } = this.binds;
    return Object.keys(pad).find(a => pad[a] === n) || SPARE_PAD[n];
  }

  startCapture(kind, done) { this.finishCapture(null); this.capture = { kind, done }; }
  finishCapture(value) {
    const c = this.capture;
    this.capture = null;
    c?.done(value);
  }

  // Controllers send no events, so look at them once a frame.
  poll(now) {
    let pads = [];
    try { pads = [...(navigator.getGamepads?.() || [])].filter(p => p && p.connected); } catch { return; }   // blocked by the page around us
    const isDown = b => b.pressed || b.value > 0.5;
    const busy = p => p.buttons.some(isDown) || Math.hypot(p.axes[0] || 0, p.axes[1] || 0) > 0.5;
    // stay with the controller in use; another takes over when it is touched and the current one is idle
    let p = pads.find(q => q.index === this.pad.index);
    if (!p || !busy(p)) p = pads.find(busy) || p;
    if (!p) { this.pad.x = this.pad.y = 0; return; }
    if (p.index !== this.pad.index) this.pad = { x: 0, y: 0, down: [], index: p.index };
    const was = this.pad.down, down = p.buttons.map(isDown);
    const fresh = down.map((d, i) => (d && !was[i] ? i : -1)).filter(i => i >= 0);
    this.pad.down = down;
    const ax = p.axes[0] || 0, ay = p.axes[1] || 0, m = Math.hypot(ax, ay);
    const k = m > 0.2 ? Math.min(1, (m - 0.2) / 0.7) / m : 0;           // ignore a stick that does not quite centre
    this.pad.x = ax * k; this.pad.y = ay * k;
    if (fresh.length || k) {
      const kind = /054c|playstation|dualsense|dualshock|wireless controller/i.test(p.id) ? 'ps' : 'xbox';
      if (kind !== this.padKind) { this.padKind = kind; this.device = null; }
      this.use('pad');
    }

    if (this.capture) { if (this.capture.kind === 'pad' && fresh.length) this.finishCapture(fresh[0]); return; }
    if (fresh.some(n => this.padActionOf(n) === 'menu')) { this.onEscape(); return; }
    if (this.enabled) {
      for (const n of fresh) { const a = this.padActionOf(n); if (a && !DIRS[a]) this.press(a); }
      return;
    }
    // menus always use the bottom button, the right button and the d-pad or stick, whatever the player has changed
    if (fresh.includes(0)) this.onMenu('ok');
    else if (fresh.includes(1)) this.onMenu('back');
    const sx = Math.abs(this.pad.x) > 0.5 ? this.pad.x : 0, sy = Math.abs(this.pad.y) > 0.5 ? this.pad.y : 0;
    const dir = down[12] ? 'up' : down[13] ? 'down' : down[14] ? 'left' : down[15] ? 'right'
      : sy && Math.abs(sy) >= Math.abs(sx) ? (sy < 0 ? 'up' : 'down') : sx ? (sx < 0 ? 'left' : 'right') : null;
    if (dir !== this.repeat.dir) { this.repeat = { dir, at: now + 380 }; if (dir) this.onMenu(dir); }
    else if (dir && now > this.repeat.at) { this.repeat.at = now + 130; this.onMenu(dir); }
  }

  press(p) { if (this.presses.length < 8) this.presses.push(p); }

  release() {
    this.held.clear();
    this.presses.length = 0;
    this.endStick?.();
  }

  read() {
    let mx = this.stick.x, my = this.stick.y;
    if (!mx && !my) { mx = this.pad.x; my = this.pad.y; }
    const dirs = [...this.held.values()];
    for (const d in DIRS) if (this.pad.down[this.binds.pad[d]]) dirs.push(d);
    if (dirs.length) {
      let kx = 0, ky = 0;
      for (const d of dirs) { kx += DIRS[d][0]; ky += DIRS[d][1]; }
      kx = Math.sign(kx); ky = Math.sign(ky);
      const m = Math.hypot(kx, ky);
      if (m) { mx = kx / m; my = ky / m; }
    }
    return { mx, my, presses: this.presses.splice(0) };
  }
}
