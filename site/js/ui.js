// Menus and the heads-up display (plain DOM on top of the canvas).
import { SPELLS, SPELL_IDS, MAX_HP, FOES } from './config.js';
import { spellFor, cooldownOf, canShatter } from './sim.js';
import { UPGRADES, UPGRADE_IDS } from './upgrades.js';

export const $ = sel => document.querySelector(sel);
export const $$ = sel => [...document.querySelectorAll(sel)];

// cell order in assets/icons.webp
const ICONS = [...SPELL_IDS, 'F', 'I', 'L'];
export function iconStyle(el, id) {
  const i = ICONS.indexOf(id);
  el.style.backgroundImage = 'url(assets/icons.webp)';
  el.style.backgroundSize = ICONS.length * 100 + '% 100%';
  el.style.backgroundPosition = (i / (ICONS.length - 1)) * 100 + '% 0';
}

// cells of assets/upgrades.webp: six to a row, in the order of upgrades.js
const COLS = 6, ROWS = Math.ceil((UPGRADE_IDS.length + 1) / COLS);
export function badgeStyle(el, id) {
  const i = UPGRADE_IDS.indexOf(id);
  el.style.backgroundImage = 'url(assets/upgrades.webp)';
  el.style.backgroundSize = `${COLS * 100}% ${ROWS * 100}%`;
  el.style.backgroundPosition = `${(i % COLS) / (COLS - 1) * 100}% ${Math.floor(i / COLS) / (ROWS - 1) * 100}%`;
}

// the cards to choose from when levelling up
export function showOffer(level, ids, ranks, choose) {
  $('#levelTitle').textContent = `Level ${level}!`;
  const box = $('#offer'), open = performance.now() + 450;         // a thumb still hammering Cast should not choose
  box.classList.add('wait');
  setTimeout(() => box.classList.remove('wait'), 450);
  box.replaceChildren(...ids.map(id => {
    const u = UPGRADES[id], rank = (ranks[id] || 0) + 1, b = document.createElement('button');
    b.className = 'upgrade';
    b.innerHTML = '<span class="badge"></span><span><small><span></span><span></span></small><b></b><i></i></span>';
    badgeStyle(b.firstChild, id);
    const [kind, count] = b.querySelectorAll('small span');
    kind.textContent = u.kind;
    count.textContent = rank === 1 ? 'New' : `Rank ${rank} of ${u.max}`;
    b.querySelector('b').textContent = u.name;
    b.querySelector('i').textContent = u.text(rank);
    const pick = () => { if (performance.now() > open) choose(id); };
    b.addEventListener('click', pick);
    // a second finger makes no click while the other thumb is still on the stick
    let finger = null;
    b.addEventListener('pointerdown', e => { finger = e.pointerType === 'touch' && !e.isPrimary && performance.now() > open ? e.pointerId : null; });
    b.addEventListener('pointerup', e => { if (e.pointerId === finger) pick(); });
    return b;
  }));
}

export function showOwned(ranks) {
  const ids = UPGRADE_IDS.filter(id => ranks?.[id]);
  $('#owned').classList.toggle('hidden', !ids.length);
  $('#owned').replaceChildren(...ids.map(id => {
    const el = document.createElement('span'), n = document.createElement('b');
    badgeStyle(el, id); el.title = UPGRADES[id].name; n.textContent = ranks[id]; el.append(n);
    return el;
  }));
}

const DESCRIBE = {
  fireball: 'A huge, fast fireball that bursts on your rival. A near miss still singes them.',
  meteor: 'Three meteors in a row, each aimed at where your rival is standing. Watch for the red marks and keep changing direction.',
  beam: 'Three seconds of laser from your staff that slowly pushes your rival back. Keep moving to steer it.',
  armor: 'Ice plates for 10 seconds that block 30% of damage and heal you 2% a second. Cast again to shatter them early, hurting and pushing away a rival close by.',
  steam: 'A three second jet of steam. Light damage, a gentle push, and a slow that lingers for 2 seconds.',
  blizzard: 'A storm on your rival’s spot for 10 seconds. Slows both wizards, hurts only your rival.',
  zipzap: 'Dash half the arena. Cross your rival to shock and paralyse them.',
  thunderclap: 'Lightning strikes your own spot: huge if your rival is right there, lighter nearby.',
  icicles: 'Three charged icicles fired in a fan. A hit paralyses for half a second.',
  deafen: 'A rainbow shockwave across a quarter circle in front of you. Your rival cannot cast for 3 seconds.',
};

const pips = combo => [...combo].map(c => `<i class="pip ${c}"></i>`).join('');

export function screen(name) {
  for (const s of $$('.screen')) s.classList.toggle('on', s.id === 's-' + name);
  document.body.classList.toggle('in-screen', !!name);
  document.dispatchEvent(new CustomEvent('screenchange', { detail: name }));
}

export class Hud {
  constructor() {
    const bar = $('#spells');
    this.cells = {};
    for (const id of SPELL_IDS) {
      const el = document.createElement('button');
      el.className = 'spell';
      el.innerHTML = `<span class="art"><span class="cd"></span><b></b></span><span class="combo">${pips(SPELLS[id].combo)}</span>`;
      el.title = `${SPELLS[id].name} (${SPELLS[id].cd}s)`;
      iconStyle(el.querySelector('.art'), id);
      el.addEventListener('click', () => this.tip(SPELLS[id].name));
      bar.appendChild(el);
      this.cells[id] = { el, cd: el.querySelector('.cd'), text: el.querySelector('b'), last: '' };
    }
    for (const b of $$('#pad .orb')) iconStyle(b.querySelector('.ic'), b.dataset.press);
    const list = $('#book');
    for (const id of SPELL_IDS) {
      const S = SPELLS[id];
      const li = document.createElement('li');
      li.innerHTML = `<span class="art"></span><div><h3>${S.name} <span class="combo">${pips(S.combo)}</span></h3><p>${DESCRIBE[id]} <em>Cooldown ${S.cd}s.</em></p></div>`;
      iconStyle(li.querySelector('.art'), id);
      list.appendChild(li);
    }
    this.cache = {};
  }

  tip(text, ms = 1600) {
    const t = $('#tip');
    t.textContent = text;
    t.classList.add('on');
    clearTimeout(this.tipTimer);
    this.tipTimer = setTimeout(() => t.classList.remove('on'), ms);
  }

  banner(text, ms = 0) {
    const b = $('#banner');
    if (this.cache.banner === text) return;
    this.cache.banner = text;
    b.textContent = text;
    b.classList.toggle('long', text.length > 8);
    b.classList.remove('pop');
    if (text) { void b.offsetWidth; b.classList.add('pop'); }
    clearTimeout(this.bannerTimer);
    if (ms) this.bannerTimer = setTimeout(() => this.banner(''), ms);
  }

  // the tutorial's card, and a glow on the button to press next
  lesson(view) {
    const box = $('#tut');
    box.classList.toggle('hidden', !view);
    const key = view ? JSON.stringify(view) : '';
    if (this.cache.lesson === key) return;
    this.cache.lesson = key;
    for (const b of $$('#pad button')) b.classList.toggle('hint', !!view && b.dataset.press === view.hint);
    $('#joybase').classList.toggle('hint', view?.hint === 'move');
    if (!view) return;
    $('#tutTitle').textContent = view.title;
    $('#tutText').textContent = view.text;
    $('#tutCount').textContent = `${view.n}/${view.total}`;
    $('#tutBar i').style.width = (view.n - (view.good ? 0 : 1)) / view.total * 100 + '%';
    $('#tutNext').textContent = view.button || 'Skip';
    $('#tutNext').classList.toggle('main', !!view.button);
    const icon = $('#tutIcon');
    icon.classList.toggle('hidden', !view.spell);
    if (view.spell) iconStyle(icon, view.spell);
    box.classList.toggle('good', view.good);
  }

  names(a, b) { $('#hp0 .name').textContent = a; $('#hp1 .name').textContent = b; }

  reset() {
    this.cache = {};
    clearTimeout(this.bannerTimer);
    $('#banner').textContent = '';
    for (const c of Object.values(this.cells)) c.last = '';
    this.lesson(null);
  }

  // the bars of the wave mode: your health, the wave or its boss, and experience
  waves(snap, me) {
    const w = snap.w[me], v = snap.wave, set = (key, value, apply) => { if (this.cache[key] !== value) { this.cache[key] = value; apply(value); } };
    set('hp0', `${Math.ceil(w.hp)}/${w.max}`, text => { $('#hp0 .bar i').style.width = w.hp / w.max * 100 + '%'; $('#hp0 b').textContent = text; });
    const bosses = snap.foes.filter(f => FOES[f.k].boss), hp = bosses.reduce((s, f) => s + Math.max(0, f.hp), 0), max = bosses.reduce((s, f) => s + f.max, 0);
    const share = Math.ceil((max ? hp / max : v.done) * 100);
    set('boss', !!max, on => $('#hp1').classList.toggle('boss', on));
    set('title', max ? (bosses.length > 1 ? 'Two kings' : FOES[bosses[0].k].name) : `Wave ${v.n + 1} of ${v.of}`, text => { $('#hp1 .name').textContent = text; });
    set('hp1', share, n => { $('#hp1 .bar i').style.width = n + '%'; $('#hp1 b').textContent = n + '%'; });
    set('xp', Math.round(Math.min(1, w.xp / w.need) * 100), n => { $('#xp i').style.width = n + '%'; });
    set('level', w.level + 1, n => { $('#xp b').textContent = 'Level ' + n; });
  }

  update(snap, me) {
    if (snap.wave) this.waves(snap, me);
    else for (let i = 0; i < 2; i++) {
      const hp = Math.ceil(snap.w[i].hp);
      if (this.cache['hp' + i] !== hp) {
        this.cache['hp' + i] = hp;
        $(`#hp${i} .bar i`).style.width = (hp / MAX_HP) * 100 + '%';
        $(`#hp${i} b`).textContent = hp + '%';
      }
    }
    const w = snap.w[me];
    const ready = spellFor(w.orbs.split(''));
    for (const id of SPELL_IDS) {
      const cell = this.cells[id], S = SPELLS[id];
      const active = id === 'armor' && w.armor > 0 ? w.armor : w.chan?.s === id ? S.duration - w.chan.t : 0;
      const cd = cooldownOf(w, id), full = w.cdMax?.[SPELL_IDS.indexOf(id)] || S.cd;
      const key = `${active > 0 ? 'a' + Math.ceil(active) : cd > 0 ? Math.ceil(cd * 8) : ''}|${ready === id}|${w.silence > 0}`;
      if (cell.last === key) continue;
      cell.last = key;
      cell.el.classList.toggle('ready', ready === id);
      cell.el.classList.toggle('muted', w.silence > 0);
      cell.el.classList.toggle('active', active > 0);
      cell.cd.style.background = cd > 0 && !active ? `conic-gradient(transparent ${(1 - cd / full) * 360}deg, rgba(10,6,20,.78) 0)` : 'none';
      cell.text.textContent = active > 0 ? Math.ceil(active) : cd > 0 ? Math.ceil(cd) : '';
    }
    if (this.cache.orbs !== w.orbs) {
      this.cache.orbs = w.orbs;
      $$('#orbslots i').forEach((el, k) => {
        const o = w.orbs[k];
        el.className = o ? 'full ' + o : '';
        if (o) iconStyle(el, o); else el.removeAttribute('style');
      });
    }
    const cast = $('#castBtn');
    const cd = ready ? cooldownOf(w, ready) : 0;
    const shatter = ready === 'armor' && canShatter(w);
    const state = `${shatter}|${ready}|${Math.ceil(cd * 8)}|${Math.ceil(w.silence)}`;
    if (this.cache.cast !== state) {
      this.cache.cast = state;
      const art = cast.querySelector('.ic');
      if (ready) iconStyle(art, ready); else art.removeAttribute('style');
      cast.classList.toggle('armed', !!ready && cd <= 0);
      cast.classList.toggle('cooling', cd > 0);
      cast.querySelector('.cd').style.background = cd > 0 ? `conic-gradient(transparent ${(1 - cd / (w.cdMax?.[SPELL_IDS.indexOf(ready)] || SPELLS[ready].cd)) * 360}deg, rgba(10,6,20,.75) 0)` : 'none';
      cast.querySelector('small').textContent = cd > 0 ? Math.ceil(cd) : '';
      cast.querySelector('em').textContent = w.silence > 0 ? `Silenced ${Math.ceil(w.silence)}` : shatter ? 'Shatter' : ready ? SPELLS[ready].name : 'Cast';
      cast.classList.toggle('muted', w.silence > 0);
    }
  }
}
