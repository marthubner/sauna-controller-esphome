/* sauna-card – Sauna (SAWO 6 kW + ESP32 controller) for David's HA, 26 Dec 2026.
 * Source: sauna-controller/ha/sauna-card.js (registered as an inline dashboard resource).
 *   type: custom:sauna-card            -> now: status, start/stop, program, temperature, length, light
 *   type: custom:sauna-card, mode: plan -> plans: tab 'Jednorázově' (day row + time field) and tab 'Týdenní plán'
 *     (7-day strip + editor for the chosen day); in the 'now' card the plan opens in place via the 'Plán' row
 *   type: custom:sauna-card, mode: service -> status list for the subview (connections, fuse, phases, panel)
 * Same words and colours as the 7" panel at the sauna. Everything else (history, currents, service) lives
 * in the subview, not here. */
const E = {
  sw: 'switch.sauna', light: 'switch.sauna_light', t: 'sensor.sauna_temperature',
  tgt: 'number.sauna_target_temperature', len: 'number.sauna_session_length', prog: 'select.sauna_program',
  ready: 'binary_sensor.sauna_ready', heat: 'binary_sensor.sauna_heating', door: 'binary_sensor.sauna_door',
  fault: 'binary_sensor.sauna_fault', ftxt: 'sensor.sauna_fault_description', ack: 'button.sauna_acknowledge_fault',
  online: 'binary_sensor.sauna_status', left: 'sensor.sauna_remaining', pwr: 'sensor.sauna_power', kwh: 'sensor.sauna_energy_today',
  remote: 'binary_sensor.sauna_remote_start_allowed', wk: 'switch.sauna_weekly_plan', cab: 'button.sauna_cabin_checked',
};
const SV = {
  disp: 'binary_sensor.sauna_display_link', fuse: 'binary_sensor.sauna_relay_supply', volt: 'sensor.sauna_voltage_l1',
  i1: 'sensor.sauna_current_l1', i2: 'sensor.sauna_current_l2', i3: 'sensor.sauna_current_l3', restart: 'button.sauna_restart',
  bl: 'light.sauna_display_backlight', lux: 'sensor.sauna_display_room_light', prox: 'sensor.sauna_display_proximity',
  ptemp: 'sensor.sauna_display_room_temperature', phum: 'sensor.sauna_display_room_humidity',
  // statistics (controller) + panel settings (display)
  sn: 'sensor.sauna_sessions_today', sup: 'sensor.sauna_last_heat_up', smax: 'sensor.sauna_max_temperature_today',
  theme: 'select.sauna_display_theme', abri: 'switch.sauna_display_auto_brightness', bri: 'number.sauna_display_brightness',
  night: 'switch.sauna_display_night_screen_off', nfrom: 'time.sauna_display_night_from', nto: 'time.sauna_display_night_to',
  pxm: 'number.sauna_display_proximity_wake_distance', idle: 'number.sauna_display_dim_delay', idlep: 'number.sauna_display_dim_brightness',
  soff: 'button.sauna_display_screen_off', swake: 'button.sauna_display_wake', prestart: 'button.sauna_display_restart',
};
// one-off plan (controller): ready at a date + time with a program; also set on the panel
const OP = { on: 'switch.sauna_one_off_plan', at: 'datetime.sauna_one_off_plan_time', prog: 'select.sauna_one_off_plan_program' };
const DAYS = [['po', 'Po', 'Pondělí'], ['ut', 'Út', 'Úterý'], ['st', 'St', 'Středa'], ['ct', 'Čt', 'Čtvrtek'],
              ['pa', 'Pá', 'Pátek'], ['so', 'So', 'Sobota'], ['ne', 'Ne', 'Neděle']];
const DK = { po: 'mon', ut: 'tue', st: 'wed', ct: 'thu', pa: 'fri', so: 'sat', ne: 'sun' };   // entity IDs are English
const DE = d => ({ on: `switch.sauna_weekly_plan_${DK[d]}`, time: `time.sauna_weekly_plan_${DK[d]}_time`, prog: `select.sauna_weekly_plan_${DK[d]}_program` });
const PROGS = [['Finská', 90, 120], ['Klasická', 80, 180], ['Jemná', 65, 180], ['Bio', 55, 120]];   // = panel presets
const C = { acc: '#ff8a00', ok: '#66bb6a', warn: '#ffa726', err: '#ef5350', sec: 'var(--secondary-text-color)' };
const HEAT_RATE = 1.1;   // °C per minute, same estimate as the panel

const dur = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} min`;
const hm = d => `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
const pad = n => String(n).padStart(2, '0');
const dtStr = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:00`;
const dayWord = d => { const t = new Date(); t.setHours(0, 0, 0, 0); const k = Math.round((new Date(d).setHours(0, 0, 0, 0) - t) / 864e5);
  return k === 0 ? 'dnes' : k === 1 ? 'zítra' : `${d.getDate()}. ${d.getMonth() + 1}.`; };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

class SaunaCard extends HTMLElement {
  setConfig(c) { this._c = { mode: 'control', ...c }; this._sig = ''; this._p = {}; if (this._sel == null) this._sel = (new Date().getDay() + 6) % 7; }
  getCardSize() { return this._c?.mode === 'plan' ? 4 : 6; }
  getGridOptions() { return { columns: 'full', rows: 'auto' }; }

  set hass(h) {
    this._h = h;
    if (!this.shadowRoot) { this.attachShadow({ mode: 'open' }); const r = this.shadowRoot; r.addEventListener('click', e => this._click(e));
      r.addEventListener('change', e => this._input(e));   // time fields: the card must not redraw while one is open
      r.addEventListener('focusin', e => { if (e.target.matches('input')) this._edit = true; });
      r.addEventListener('focusout', e => { if (e.target.matches('input')) { this._edit = false; setTimeout(() => { if (!this._edit) { this._sig = ''; this.hass = this._h; } }, 300); } }); }
    if (this._edit) return;
    // a value set here stays shown until HA reports it (no jump back to the old state on slow replies); 10 s fallback
    this._pT = this._pT || {};
    for (const e of Object.keys(this._p)) {
      const pv = String(this._p[e]), st = h.states[e]?.state, pt = this._pT[e];
      if (!pt || pt.v !== pv) { this._pT[e] = { v: pv, t: Date.now() }; continue; }
      const same = st != null && (e === OP.at ? Math.abs(new Date(st.replace(' ', 'T')) - new Date(pv.replace(' ', 'T'))) < 30e3
        : e.startsWith('time.') ? st.slice(0, 5) === pv.slice(0, 5) : parseFloat(st) === parseFloat(pv));
      if (same || Date.now() - pt.t > 10000) { delete this._p[e]; delete this._pT[e]; }
    }
    const ids = [...Object.values(E), ...DAYS.flatMap(d => Object.values(DE(d[0]))), ...Object.values(SV), ...Object.values(OP)];
    const sig = ids.map(i => h.states[i]?.state + (i === E.t ? '' : '')).join('|') + '|' + JSON.stringify(this._p) + '|' + this._sel + '|' + this._msg + '|' + this._ptab + '|' + this._view + '|' + !!this._ask + '|' + (h.states[SV.bl]?.attributes?.brightness ?? '')
      + '|' + Math.floor(Date.now() / 60000);
    if (sig === this._sig) return;
    this._sig = sig;
    const m = this._c.mode, body = m === 'plan' ? this._plan(false) : m === 'service' ? this._service()
      : (this._view === 'plan' ? this._plan(true) : this._control());
    this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card>${body}${this._ask && m !== 'plan' && m !== 'service' && this._view !== 'plan' ? this._askHtml : ''}</ha-card>`;
  }
  connectedCallback() { this._tick = setInterval(() => { if (this._h) this.hass = this._h; }, 30000); }
  disconnectedCallback() { clearInterval(this._tick); }

  st(e) { return this._h.states[e]; }
  s(e) { return this._h.states[e]?.state; }
  n(e) { const v = parseFloat(this._p[e] ?? this.s(e)); return isNaN(v) ? NaN : v; }
  on(e) { return this.s(e) === 'on'; }
  call(d, sv, data) { const [dom, srv] = [d, sv]; this._h.callService(dom, srv, data); }

  /* ---------- now ---------- */
  _control() {
    const online = this.s(E.online) !== 'off' && this.st(E.sw) && this.s(E.sw) !== 'unavailable';
    const on = this.on(E.sw), ready = this.on(E.ready), door = this.on(E.door), fault = this.on(E.fault);
    const t = this.n(E.t), tg = this.n(E.tgt), len = this.n(E.len), left = this.n(E.left);
    // alert bar (one, most important first)
    let al = '';
    // controller off (usually the sauna breaker): a plain note, not an alarm; controls wait until it is back
    if (!online) al = `<div class="note"><ha-icon icon="mdi:power-plug-off-outline"></ha-icon><span>Řídicí jednotka sauny není připojená (nejspíš je vypnutý jistič sauny). Ovládání se vrátí, až se připojí.</span></div>`;
    else if (fault) al = this._alert(C.err, 'mdi:alert-octagon', `Porucha: ${esc(this.s(E.ftxt))}`,
      `<button class="ab" data-act="ack">Potvrdit</button>`);
    else if (on && door) al = this._alert(C.warn, 'mdi:door-open', 'Dveře jsou otevřené – topení se pozastaví, po 10 min sauna skončí');
    // state + when
    let dot = 'var(--disabled-text-color, #888)', word = 'Vypnuto', eta = '';
    if (!online) { word = 'Nepřipojeno'; }
    else if (fault) { dot = C.err; word = 'Porucha'; }
    else if (on && door) { dot = C.warn; word = 'Pozastaveno'; }
    else if (on && ready) {
      dot = C.ok; word = 'Připraveno';
      if (!isNaN(left) && left > 0) eta = `Vypne se za ${dur(Math.round(left))} <span class="dim">· v ${hm(new Date(Date.now() + left * 60000))}</span>`;
    } else if (on) {
      dot = C.acc; word = 'Nahřívá se';
      if (!isNaN(t) && !isNaN(tg)) { const m = Math.max(1, Math.ceil((tg - t) / HEAT_RATE));
        eta = `Připraveno za ${dur(m)} <span class="dim">· kolem ${hm(new Date(Date.now() + m * 60000))}</span>`; }
    }
    const fr = isNaN(t) || isNaN(tg) ? 0 : Math.max(0, Math.min(1, (t - 20) / Math.max(1, tg - 20)));
    const barc = !on ? 'var(--divider-color)' : door ? C.warn : ready ? C.ok : C.acc;
    // main action
    let mb;
    if (!online || fault) mb = `<button class="main" disabled>${on ? 'Vypnout' : 'Zapnout'}</button>`;
    else if (on) mb = `<button class="main stop" data-act="stop">Vypnout</button>`;
    else if (door) mb = `<button class="main" disabled>Zapnout</button>`;   // the controller refuses a remote start with the door open
    else mb = `<button class="main go" data-act="start">Zapnout</button>`;
    if (this._ask && (on || !online || fault || door)) this._ask = false;
    this._askHtml = this._ask ? `<div class="askw"><div class="ask"><div class="aq"><b>Zapnout saunu?</b><span>Potvrzujete, že na kamnech ani v jejich blízkosti nic neleží a v kabině nikdo není zavřený.</span></div>
      <div class="aa"><button class="main" data-act="ask-no">Zrušit</button><button class="main go" data-act="ask-yes">Ano, zapnout</button></div></div></div>` : '';   // overlay: nothing in the flyout moves
    const note = this._msg ? `<div class="note">${this._msg}</div>`
      : (online && !on && !fault && door ? `<div class="note"><ha-icon icon="mdi:door-open"></ha-icon><span>Dveře sauny jsou otevřené. Po zavření půjde sauna zapnout.</span></div>` : '');
    // program chips
    const cur = this.s(E.prog);
    const chips = PROGS.map(p => `<button class="chip ${cur === p[0] ? 'sel' : ''}" data-act="prog" data-v="${p[0]}" ${online ? '' : 'disabled'}>${p[0]}<span>${p[1]} °C</span></button>`).join('')
      + (cur === 'Vlastní' ? `<span class="chip sel own">Vlastní</span>` : '');
    const lenLbl = on && ready ? 'Zbývá' : (on ? 'Po nahřátí' : 'Délka');
    const lenVal = on && ready && !isNaN(left) ? left : len;
    const lightOn = this.on(E.light);
    const pw = this.n(E.pwr), kwh = this.n(E.kwh);
    const meta = [on && !isNaN(pw) ? `${(pw / 1000).toLocaleString('cs-CZ', { maximumFractionDigits: 1, minimumFractionDigits: 1 })} kW` : '',
                  !isNaN(kwh) ? `dnes ${kwh.toLocaleString('cs-CZ', { maximumFractionDigits: 1, minimumFractionDigits: 1 })} kWh` : ''].filter(Boolean).join(' · ');
    return `${al}
<div class="hero">
  <div class="hl">
    <div class="state"><span class="dot" style="background:${dot}"></span>${word}</div>
    <div class="temp" data-act="more" data-e="${E.t}">${isNaN(t) ? '–' : Math.round(t)}<span class="u">°C</span><span class="tg">/ ${isNaN(tg) ? '–' : tg} °C</span></div>
    <div class="eta">${eta || '&nbsp;'}</div>
  </div>
  ${mb}
</div>
${on ? `<div class="bar"><div style="width:${Math.max(3, fr * 100)}%;background:${barc}"></div></div>` : ''}
${note}
<div class="sect">Program</div>
<div class="chips">${chips}</div>
<div class="steps">
  ${this._step('Teplota', `${isNaN(tg) ? '–' : tg} °C`, E.tgt, 5, 40, 105, online)}
  ${this._step(lenLbl, isNaN(lenVal) ? '–' : `${Math.floor(lenVal / 60)}:${String(Math.round(lenVal) % 60).padStart(2, '0')} h`, E.len, 15, 30, 300, online)}
</div>
<div class="foot">
  <button class="light ${lightOn ? 'lon' : ''}" data-act="light" ${online ? '' : 'disabled'}><ha-icon icon="${lightOn ? 'mdi:lightbulb-on' : 'mdi:lightbulb-outline'}"></ha-icon>Světlo</button>
  <span class="meta">${meta}</span>
</div>
<button class="row" data-act="view" data-v="plan"><ha-icon icon="mdi:calendar-week"></ha-icon>
  <div class="rx"><div class="rt">Plán</div><div class="rs">${this.s(E.wk) === 'unavailable' ? 'nedostupný, dokud se řídicí jednotka nepřipojí' : this._once() || (this.on(E.wk) ? (this._next() ? 'Týdenní · příště ' + this._next() : 'Týdenní · žádný den není zapnutý') : 'Vypnutý')}</div></div>
  <ha-icon class="chev" icon="mdi:chevron-right"></ha-icon></button>`;
  }
  _alert(c, ic, txt, btn = '') {
    return `<div class="alert" style="--c:${c}"><ha-icon icon="${ic}"></ha-icon><span>${txt}</span>${btn}</div>`;
  }
  _step(lbl, val, ent, step, min, max, en) {
    return `<div class="step"><div class="sl">${lbl}</div><div class="sr">
      <button data-act="step" data-e="${ent}" data-d="${-step}" data-min="${min}" data-max="${max}" ${en ? '' : 'disabled'}>−</button>
      <span class="sv">${val}</span>
      <button data-act="step" data-e="${ent}" data-d="${step}" data-min="${min}" data-max="${max}" ${en ? '' : 'disabled'}>+</button></div></div>`;
  }

  /* ---------- plan ---------- */
  _dayInfo(i) {
    const e = DE(DAYS[i][0]); const tm = (this._p[e.time] ?? this.s(e.time) ?? '').slice(0, 5);
    return { e, on: this.on(e.on), time: tm.replace(/^0/, ''), raw: tm, prog: this.s(e.prog) };
  }
  _once() {   // "Jednorázově dnes 19:00 · Finská" while the one-off plan is armed, or ''
    const v = this.s(OP.at); if (!this.on(OP.on) || !v || v === 'unknown') return '';
    const d = new Date(v.replace(' ', 'T')); return `Jednorázově ${dayWord(d)} ${hm(d)} · ${esc(this.s(OP.prog))}`;
  }
  _next() {   // "čt 18:30 · Finská" for the next planned session, or ''
    if (!this.on(E.wk)) return '';
    const now = new Date(), wd = (now.getDay() + 6) % 7, nowm = now.getHours() * 60 + now.getMinutes();
    for (let k = 0; k < 8; k++) {
      const i = (wd + k) % 7, d = this._dayInfo(i); if (!d.on || !d.raw) continue;
      const [H, M] = d.raw.split(':').map(Number); if (k === 0 && H * 60 + M <= nowm) continue;
      const when = k === 0 ? 'dnes' : k === 1 ? 'zítra' : DAYS[i][1].toLowerCase();
      return `${when} ${d.time} · ${d.prog}`;
    }
    return '';
  }
  _heat(prog) {   // minutes to heat up for a program, from the cabin temperature now (20 °C if unknown)
    const p = PROGS.find(x => x[0] === prog) || PROGS[0], t = this.n(E.t), t0 = isNaN(t) ? 20 : Math.min(t, p[1]);
    return Math.max(0, Math.ceil((p[1] - t0) / HEAT_RATE));
  }
  _opSoon() {   // earliest sensible ready time: heat-up + 15 min, on a quarter hour
    const d = new Date(Date.now() + (this._heat(this.s(OP.prog)) + 15) * 60e3); d.setSeconds(0, 0);
    d.setMinutes(Math.ceil(d.getMinutes() / 15) * 15); return d;
  }
  _opDraft() {   // the one-off time shown: the saved one while armed or just edited, else a suggestion (today 18:00 or the earliest possible, late evening -> tomorrow 18:00)
    const st = this.st(OP.at), v = this._p[OP.at] ?? st?.state, now = new Date();
    const d = v && !['unknown', 'unavailable'].includes(v) ? new Date(v.replace(' ', 'T')) : null;
    if (d && !isNaN(d) && (this.on(OP.on) || this._p[OP.at] || (d > now && now - new Date(st.last_changed) < 6 * 3600e3))) return d;
    let t = this._opSoon(); const ev = new Date(now); ev.setHours(18, 0, 0, 0);
    if (t < ev) t = ev;
    if (t.getHours() >= 22 || t.getDate() !== now.getDate()) { t = new Date(ev); t.setDate(t.getDate() + 1); }
    return t;
  }
  _setOp(d) {   // show at once, save after a short pause (several taps = one call)
    const v = dtStr(d), h = this._h; this._p[OP.at] = v; this._sig = ''; this.hass = h;
    clearTimeout(this._pt); this._pt = setTimeout(() => { h.callService('datetime', 'set_value', { entity_id: OP.at, datetime: v }); }, 500);
  }
  _plan(inCard) {
    const wk = this.on(E.wk), po = this.on(OP.on), hasOnce = !!this.st(OP.on);
    const tab = hasOnce ? (this._ptab ?? 'once') : 'week';
    const cab = `Plán z Home Assistant se spustí, jen když od poslední kontroly kabiny nikdo neotevřel dveře${this.st(E.remote) ? (this.on(E.remote) ? ' (teď splněno)' : ' (teď nesplněno – zkontrolujte kabinu)') : ''}.`;
    const seg = !hasOnce ? '' : `
<div class="seg">
  <button class="sg ${tab === 'once' ? 'sel' : ''}" data-act="ptab" data-v="once"><span class="sgt">Jednorázově</span><span class="sgs ${po ? 'son' : ''}">${po ? 'zapnuto' : 'vypnuto'}</span></button>
  <button class="sg ${tab === 'week' ? 'sel' : ''}" data-act="ptab" data-v="week"><span class="sgt">Týdenní plán</span><span class="sgs ${wk ? 'son' : ''}">${wk ? 'zapnutý' : 'vypnutý'}</span></button>
</div>`;
    return `
${inCard ? `<button class="back" data-act="view" data-v="control"><ha-icon icon="mdi:chevron-left"></ha-icon>Zpět na saunu</button>` : ''}
${seg}
${tab === 'once' ? this._planOnce(cab) : this._planWeek(hasOnce ? cab : '')}`;
  }
  _planOnce(cab) {
    const po = this.on(OP.on), d = this._opDraft(), now = new Date(), pprog = this.s(OP.prog);
    const t0 = new Date(); t0.setHours(0, 0, 0, 0);
    const k = Math.round((new Date(d).setHours(0, 0, 0, 0) - t0) / 864e5);
    const cells = [0, 1, 2, 3, 4, 5, 6].map(i => { const x = new Date(); x.setDate(x.getDate() + i);
      const lbl = i === 0 ? 'Dnes' : i === 1 ? 'Zítra' : DAYS[(x.getDay() + 6) % 7][1];
      return `<button class="day ${i === k ? 'on sel' : ''}" data-act="pday" data-k="${i}"><span class="dn">${lbl}</span><span class="dt">${x.getDate()}. ${x.getMonth() + 1}.</span></button>`; }).join('');
    const chips = PROGS.map(p => `<button class="chip ${pprog === p[0] ? 'sel' : ''}" data-act="pprog" data-v="${p[0]}">${p[0]}<span>${p[1]} °C</span></button>`).join('');
    const start = new Date(d.getTime() - this._heat(pprog) * 60e3), late = start <= now;
    const when = `${dayWord(d)} v ${hm(d)}`;
    return `
<div class="ph">
  <div><div class="pt">${po ? 'Zapnuto' : 'Vypnuto'}</div>
  <div class="ps">${po ? `Připraveno ${when} · ${esc(pprog)}` : 'Vyberte den, čas a program, pak plán zapněte'}</div></div>
  <button class="tog ${po ? 'ton' : ''}" data-act="pon" aria-label="Jednorázový plán"><span></span></button>
</div>
<div class="days pick">${cells}</div>
<div class="step"><div class="sl">Připraveno v</div><div class="sr">
  <button data-act="ptime" data-d="-15" aria-label="o 15 minut dřív" ${d.getTime() - 15 * 60e3 <= now.getTime() ? 'disabled' : ''}>−</button>
  <input class="tin" type="time" step="300" data-k="op" value="${pad(d.getHours())}:${pad(d.getMinutes())}" aria-label="Čas">
  <button data-act="ptime" data-d="15" aria-label="o 15 minut později">+</button></div></div>
<div class="chips">${chips}</div>
<div class="sum ${late ? 'warn' : ''}"><ha-icon icon="${late ? 'mdi:alert-outline' : 'mdi:clock-start'}"></ha-icon><span>${late
  ? `Do ${hm(d)} se sauna nestihne plně nahřát – zapne se hned po zapnutí plánu.`
  : `Sauna se zapne ${dayWord(start) === dayWord(d) ? '' : dayWord(start) + ' '}kolem <b>${hm(start)}</b> a bude připravená ${when}.`}</span></div>
<div class="hint">Platí jen jednou – po spuštění se plán sám vypne. ${cab}</div>`;
  }
  _planWeek(cab) {
    const wk = this.on(E.wk), today = (new Date().getDay() + 6) % 7, nx = this._next();
    const sel = this._sel ?? today, d = this._dayInfo(sel);
    let nextIdx = -1;
    if (wk) { const now = new Date(), nowm = now.getHours() * 60 + now.getMinutes();
      for (let k = 0; k < 8 && nextIdx < 0; k++) { const i = (today + k) % 7, x = this._dayInfo(i); if (!x.on || !x.raw) continue;
        const [H, M] = x.raw.split(':').map(Number); if (k === 0 && H * 60 + M <= nowm) continue; nextIdx = i; } }
    const cells = DAYS.map((dd, i) => { const x = this._dayInfo(i);
      return `<button class="day ${x.on ? 'on' : ''} ${i === sel ? 'sel' : ''} ${i === today ? 'today' : ''} ${i === nextIdx ? 'next' : ''}" data-act="day" data-i="${i}">
        <span class="dn">${dd[1]}</span><span class="dt">${x.on ? x.time : '–'}</span><span class="dp">${x.on ? esc(x.prog) : ''}</span></button>`; }).join('');
    const chips = PROGS.map(p => `<button class="chip ${d.prog === p[0] ? 'sel' : ''}" data-act="dprog" data-v="${p[0]}">${p[0]}<span>${p[1]} °C</span></button>`).join('');
    const others = DAYS.map((x, i) => i).filter(i => i !== sel && this._dayInfo(i).on);
    const differ = d.on && others.some(i => { const x = this._dayInfo(i); return x.raw !== d.raw || x.prog !== d.prog; });
    return `
<div class="ph">
  <div><div class="pt">${wk ? 'Zapnutý' : 'Vypnutý'}</div>
  <div class="ps">${wk ? (nx ? `Příště ${nx}` : 'Žádný den není zapnutý') : 'Sauna se podle týdenního plánu nezapne'}</div></div>
  <button class="tog ${wk ? 'ton' : ''}" data-act="wk" aria-label="Týdenní plán"><span></span></button>
</div>
<div class="days ${wk ? '' : 'off'}">${cells}</div>
<div class="ed">
  <div class="er"><div class="en">${DAYS[sel][2]}</div>
    <button class="tog ${d.on ? 'ton' : ''}" data-act="don" aria-label="${DAYS[sel][2]}"><span></span></button></div>
  <div class="step ${d.on ? '' : 'dis'}"><div class="sl">Připraveno v</div><div class="sr">
    <button data-act="dtime" data-d="-15" aria-label="o 15 minut dřív">−</button>
    <input class="tin" type="time" step="300" data-k="wk" value="${d.raw || '18:00'}" aria-label="Čas">
    <button data-act="dtime" data-d="15" aria-label="o 15 minut později">+</button></div></div>
  <div class="chips ${d.on ? '' : 'dis'}">${chips}</div>
  ${differ ? `<button class="lnk" data-act="dall"><ha-icon icon="mdi:content-copy"></ha-icon>Použít ${d.time} · ${esc(d.prog)} pro všechny zapnuté dny</button>` : ''}
  <div class="hint">Každý týden: sauna se zapne sama tak, aby byla připravená v nastavený čas. ${cab}</div>
</div>`;
  }

  /* ---------- service (subview) ---------- */
  _li(ic, k, sub, v, col, ent) {
    return `<div class="li" ${ent ? `data-act="more" data-e="${ent}"` : ''}><ha-icon icon="${ic}"></ha-icon><div class="lk"><div>${k}</div>${sub ? `<div class="ls">${sub}</div>` : ''}</div>
      <div class="lv">${v}${col ? `<span class="dot" style="background:${col}"></span>` : ''}</div></div>`;
  }
  _service() {
    const S = e => this.s(e), N = e => this.n(e), f1 = v => isNaN(v) ? '–' : v.toLocaleString('cs-CZ', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    const ctl = S(E.online) === 'on', disp = S(SV.disp) === 'on', fuse = S(SV.fuse) === 'on', fault = this.on(E.fault), heat = this.on(E.heat);
    const remote = this.st(E.remote) ? this.on(E.remote) : null, v = N(SV.volt);
    const okc = C.ok, bad = C.err, mid = C.warn;
    // offline = entities unavailable: show "–" / "nepřipojeno" in grey, never a stale "OK" or "vypnuto"
    const up = e => { const x = this.s(e); return x !== undefined && x !== 'unavailable'; };
    const ctlUp = up(E.sw), panUp = up(SV.bl);
    let h = `<div class="sh">Stav</div>`;
    if (!ctlUp) h += this._li('mdi:chip', 'Řídicí jednotka', 'relé, čidla, plán', 'nepřipojeno', null, E.online);
    else h += this._li(fault ? 'mdi:alert-octagon' : 'mdi:check-circle-outline', 'Porucha', fault ? esc(S(E.ftxt)) : 'žádná', fault ? `<button class="ab" style="--c:${bad}" data-act="ack">Potvrdit</button>` : 'OK', fault ? bad : okc, fault ? null : E.ftxt);
    if (ctlUp) h += this._li('mdi:chip', 'Řídicí jednotka', 'relé, čidla, plán', ctl ? 'připojeno' : 'bez spojení', ctl ? okc : bad, E.online);
    // panel: red only when the controller is up and cannot reach it; both off together = sauna power off
    h += this._li('mdi:tablet', 'Panel u sauny', 'displej 7"', panUp || disp ? 'připojeno' : 'nepřipojeno', panUp || disp ? okc : (ctlUp ? bad : null), SV.disp);
    if (ctlUp) h += this._li('mdi:fuse', 'Napájení relé', 'za tepelnou pojistkou', fuse ? 'v pořádku' : 'vypnuto', fuse ? okc : (this.on(E.sw) ? bad : mid), SV.fuse);
    if (ctlUp && remote !== null) h += this._li('mdi:shield-lock-outline', 'Zapnutí z Home Assistant', this.on(E.door) ? 'nejdřív zavřete dveře' : 'po potvrzení kontroly kabiny', this.on(E.door) ? 'dveře otevřené' : 'povoleno', this.on(E.door) ? mid : okc, E.remote);
    h += this._li('mdi:sine-wave', 'Napětí sítě', 'L1, norma 207–253 V', isNaN(v) ? '–' : `${Math.round(v)} V`, isNaN(v) ? null : (v < 207 || v > 253 ? mid : okc), SV.volt);
    // phases: while heating each should carry ~8,3 A (6 kW / 3 / 245 V)
    const ph = [['L1', SV.i1], ['L2', SV.i2], ['L3', SV.i3]].map(([n, e]) => { const a = N(e); const low = heat && !(a > 2);
      return `<div class="pc" data-act="more" data-e="${e}" style="cursor:pointer"><div class="pn">${n}</div><div class="pa">${f1(a)} A</div><div class="pb"><div style="width:${Math.max(0, Math.min(100, (a || 0) / 10 * 100))}%;background:${low ? bad : (heat ? C.acc : 'var(--disabled-text-color,#888)')}"></div></div></div>`; }).join('');
    // today (controller statistics)
    if (this.st(SV.sn)) {
      const up = N(SV.sup), mx = N(SV.smax);
      h += `<div class="sh">Dnes</div>`;
      h += this._li('mdi:counter', 'Saunování', 'dosáhlo „připraveno“ nebo běželo ≥ 30 min', isNaN(N(SV.sn)) ? '–' : Math.round(N(SV.sn)), null, SV.sn);
      h += this._li('mdi:timer-sand', 'Poslední nahřátí', 'od zapnutí do „připraveno“', isNaN(up) ? '–' : dur(Math.round(up)), null, SV.sup);
      h += this._li('mdi:thermometer-high', 'Nejvyšší teplota', '', isNaN(mx) ? '–' : `${Math.round(mx)} °C`, null, SV.smax);
    }
    h += `<div class="sh">Fáze topení ${!ctlUp ? '' : heat ? '· topí' : '· netopí'}</div><div class="ph3">${ph}</div>`;
    h += `<div class="ls" style="font-size:12px;color:${C.sec}">Při topení má každá fáze kolem 8 A. Fáze pod 2 A po dobu 30 s = porucha „výpadek fáze“.</div>`;
    // panel
    const bl = this.st(SV.bl), blv = bl?.state === 'on' ? Math.round((bl.attributes?.brightness ?? 0) / 2.55) + ' %' : 'zhasnuto';
    const lx = N(SV.lux), px = N(SV.prox), tp = N(SV.ptemp), hu = N(SV.phum), pxm = N(SV.pxm);   // pxm also used in panel settings below
    h += `<div class="sh">Panel u sauny</div>`;
    if (!panUp) h += `<div class="ls" style="font-size:13px;color:${C.sec}">Panel není připojený. Údaje a nastavení panelu se ukážou, až se připojí.</div>`;
    else {
    h += this._li('mdi:brightness-6', 'Podsvícení', this.on(SV.abri) ? 'podle světla v místnosti' : 'ručně nastavený jas', blv, null, SV.bl);
    h += this._li('mdi:white-balance-sunny', 'Světlo v místnosti', '', isNaN(lx) ? '–' : `${Math.round(lx)} lx`, null, SV.lux);
    const pxs = isNaN(pxm) ? '' : pxm > 0 ? `probudí panel pod ${pxm.toLocaleString('cs-CZ')} m` : 'probouzení vypnuté';
    h += this._li('mdi:account-arrow-right', 'Přiblížení', pxs, isNaN(px) ? 'nikdo' : `${f1(px)} m`, null, SV.prox);
    h += this._li('mdi:home-thermometer', 'Čidlo v panelu', 'v krytu čte víc; panel ukazuje teploměr v místnosti', `${f1(tp)} °C · ${isNaN(hu) ? '–' : Math.round(hu)} %`, null, SV.ptemp);
    // panel settings (same as Nastavení on the panel); a tap opens the HA dialog to change one
    }
    if (panUp && this.st(SV.theme)) {
      const tt = e => (S(e) || '').slice(0, 5).replace(/^0/, ''), ab = this.on(SV.abri);
      h += `<div class="sh">Nastavení panelu</div>`;
      h += this._li('mdi:theme-light-dark', 'Vzhled', 'automaticky = tmavý po západu slunce', esc(S(SV.theme) ?? '–'), null, SV.theme);
      h += this._li('mdi:brightness-auto', 'Automatický jas', '', ab ? 'zapnuto' : 'vypnuto', null, SV.abri);
      if (!ab) h += this._li('mdi:brightness-6', 'Jas', '', isNaN(N(SV.bri)) ? '–' : `${Math.round(N(SV.bri))} %`, null, SV.bri);
      h += this._li('mdi:weather-night', 'Noční vypnutí obrazovky', this.on(SV.night) ? 'dotyk ji na chvíli probudí' : '', this.on(SV.night) ? 'zapnuto' : 'vypnuto', null, SV.night);   // times: own rows below (each opens its own setting)
      if (this.on(SV.night)) { h += this._li('mdi:weather-night', 'Noc od', '', tt(SV.nfrom) || '–', null, SV.nfrom); h += this._li('mdi:weather-sunny', 'Noc do', '', tt(SV.nto) || '–', null, SV.nto); }
      h += this._li('mdi:motion-sensor', 'Probuzení přiblížením', '0 = vypnuto', isNaN(pxm) ? '–' : pxm > 0 ? `${pxm.toLocaleString('cs-CZ')} m` : 'vypnuto', null, SV.pxm);
      h += this._li('mdi:brightness-4', 'Ztlumení bez dotyku', 'úvodní obrazovka', isNaN(N(SV.idle)) ? '–' : `po ${Math.round(N(SV.idle))} s na ${Math.round(N(SV.idlep))} %`, null, SV.idle);
      h += `<div class="acts"><button class="btn" data-act="press" data-e="${SV.soff}"><ha-icon icon="mdi:monitor-off"></ha-icon>Vypnout obrazovku</button>
        <button class="btn" data-act="press" data-e="${SV.swake}"><ha-icon icon="mdi:monitor"></ha-icon>Probudit</button>
        <button class="btn" data-act="restart-panel"><ha-icon icon="mdi:restart"></ha-icon>Restartovat panel</button></div>`;
    }
    if (ctlUp) h += `<div class="acts"><button class="btn" data-act="restart"><ha-icon icon="mdi:restart"></ha-icon>Restartovat řídicí jednotku</button></div>`;
    return h;
  }

  /* ---------- actions ---------- */
  _click(ev) {
    const b = ev.target.closest('[data-act]'); if (!b || b.disabled) return;
    const a = b.dataset.act, h = this._h;
    if (a === 'view') { this._view = b.dataset.v; this._sig = ''; this.hass = h; this.scrollIntoView?.({ block: 'nearest' }); return; }
    if (a === 'restart') { if (confirm('Restartovat řídicí jednotku sauny? Běžící saunování skončí.')) h.callService('button', 'press', { entity_id: SV.restart }); return; }
    if (a === 'press') { h.callService('button', 'press', { entity_id: b.dataset.e }); return; }
    if (a === 'restart-panel') { if (confirm('Restartovat panel u sauny? Sauna běží dál.')) h.callService('button', 'press', { entity_id: SV.prestart }); return; }
    if (a === 'more') { this.dispatchEvent(new CustomEvent('hass-more-info', { bubbles: true, composed: true, detail: { entityId: b.dataset.e } })); return; }
    if (a === 'start') {   // starting from HA (someone may not be at the sauna) needs a confirmation
      this._ask = true; this._sig = ''; this.hass = h;
      clearTimeout(this._askT); this._askT = setTimeout(() => { this._ask = false; this._sig = ''; this.hass = this._h; }, 15000);
      return;
    }
    if (a === 'ask-no') { this._ask = false; clearTimeout(this._askT); this._sig = ''; this.hass = h; return; }
    if (a === 'ask-yes') {
      this._ask = false; clearTimeout(this._askT);
      this._msg = '';   // the confirmation IS the cabin check: mark it first, then start (the controller needs both, in this order)
      Promise.resolve(h.callService('button', 'press', { entity_id: E.cab })).catch(() => {})
        .then(() => h.callService('switch', 'turn_on', { entity_id: E.sw }));
      clearTimeout(this._chk); this._chk = setTimeout(() => {   // the controller can refuse (door / fault): say so
        if (this.s(E.sw) !== 'on') { this._msg = '<ha-icon icon="mdi:alert-circle-outline"></ha-icon><span>Sauna se nezapnula (dveře otevřené nebo porucha). Zkuste to znovu nebo ji zapněte na panelu u sauny.</span>'; this._sig = ''; this.hass = this._h;
          setTimeout(() => { this._msg = ''; this._sig = ''; this.hass = this._h; }, 15000); } }, 6000);
    }
    else if (a === 'stop') h.callService('switch', 'turn_off', { entity_id: E.sw });
    else if (a === 'light') h.callService('switch', 'toggle', { entity_id: E.light });
    else if (a === 'ack') { if (confirm('Nejdřív zkontrolujte saunu. Potvrdit poruchu?')) h.callService('button', 'press', { entity_id: E.ack }); }
    else if (a === 'prog') h.callService('select', 'select_option', { entity_id: E.prog, option: b.dataset.v });
    else if (a === 'step') {
      const e = b.dataset.e, v = Math.max(+b.dataset.min, Math.min(+b.dataset.max, this.n(e) + +b.dataset.d));
      this._p[e] = v; this._sig = ''; this.hass = h;
      clearTimeout(this['_t' + e]); this['_t' + e] = setTimeout(() => { h.callService('number', 'set_value', { entity_id: e, value: v }); }, 400);
    }
    else if (a === 'wk') h.callService('switch', 'toggle', { entity_id: E.wk });
    else if (a === 'ptab') { this._ptab = b.dataset.v; this._sig = ''; this.hass = h; }
    else if (a === 'day') { this._sel = +b.dataset.i; this._sig = ''; this.hass = h; }
    else if (a === 'don') h.callService('switch', 'toggle', { entity_id: DE(DAYS[this._sel][0]).on });
    else if (a === 'dprog') h.callService('select', 'select_option', { entity_id: DE(DAYS[this._sel][0]).prog, option: b.dataset.v });
    else if (a === 'pon') {   // arming saves the time shown first (a suggestion may not be saved yet)
      if (this.on(OP.on)) { h.callService('switch', 'turn_off', { entity_id: OP.on }); return; }
      let d = this._opDraft(); if (d <= new Date()) d = this._opSoon();
      const v = dtStr(d), go = () => h.callService('switch', 'turn_on', { entity_id: OP.on });
      clearTimeout(this._pt); this._p[OP.at] = v;
      const cur = new Date((this.s(OP.at) || '').replace(' ', 'T'));   // state is ISO (UTC), v is local: compare as times
      if (isNaN(cur) || Math.abs(cur - d) > 30e3) h.callService('datetime', 'set_value', { entity_id: OP.at, datetime: v }).then(go);
      else go();
    }
    else if (a === 'pprog') h.callService('select', 'select_option', { entity_id: OP.prog, option: b.dataset.v });
    else if (a === 'pday') {   // same time on another day; a time already over today -> the earliest possible
      const c = this._opDraft(), d = new Date(); d.setDate(d.getDate() + +b.dataset.k); d.setHours(c.getHours(), c.getMinutes(), 0, 0);
      this._setOp(d <= new Date() ? this._opSoon() : d);
    }
    else if (a === 'ptime') {   // ±15 min within the next 7 days
      const now = new Date(); let d = new Date(this._opDraft().getTime() + +b.dataset.d * 60e3);
      d.setMinutes(Math.round(d.getMinutes() / 15) * 15, 0, 0);
      if (d <= now) return;   // never in the past (the − button is disabled there anyway)
      if (d - now <= 864e5 * 7) this._setOp(d);
    }
    else if (a === 'dall') {   // copy the chosen day's time + program to every other enabled day
      const sd = this._dayInfo(this._sel);
      DAYS.forEach((dd, i) => { if (i === this._sel) return; const x = this._dayInfo(i), e = DE(dd[0]); if (!x.on) return;
        if (x.raw !== sd.raw) h.callService('time', 'set_value', { entity_id: e.time, time: sd.raw + ':00' });
        if (x.prog !== sd.prog) h.callService('select', 'select_option', { entity_id: e.prog, option: sd.prog }); });
    }
    else if (a === 'dtime') {
      const e = DE(DAYS[this._sel][0]).time, cur = (this._p[e] ?? this.s(e) ?? '18:00').slice(0, 5).split(':').map(Number);
      let m = ((cur[0] * 60 + cur[1] + +b.dataset.d) % 1440 + 1440) % 1440; m = Math.round(m / 15) * 15 % 1440;
      const v = `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
      this._p[e] = v; this._sig = ''; this.hass = h;
      clearTimeout(this._tt); this._tt = setTimeout(() => { h.callService('time', 'set_value', { entity_id: e, time: v + ':00' }); }, 500);
    }
  }
}

SaunaCard.prototype._input = function (e) {   // typed / picked time
  const i = e.target; if (!i.matches('input.tin')) return;
  const [H, M] = (i.value || '').split(':').map(Number); if (isNaN(H) || isNaN(M)) return;
  if (i.dataset.k === 'op') { let d = new Date(this._opDraft()); d.setHours(H, M, 0, 0);
    if (d <= new Date()) { d = this._opSoon(); i.value = `${pad(d.getHours())}:${pad(d.getMinutes())}`; }   // never in the past
    const v = dtStr(d), h = this._h; this._p[OP.at] = v;   // no redraw while the field is open
    clearTimeout(this._pt); this._pt = setTimeout(() => { h.callService('datetime', 'set_value', { entity_id: OP.at, datetime: v }); }, 600); }
  else if (i.dataset.k === 'wk') { const en = DE(DAYS[this._sel][0]).time, v = `${pad(H)}:${pad(M)}`, h = this._h; this._p[en] = v;
    clearTimeout(this._tt); this._tt = setTimeout(() => { h.callService('time', 'set_value', { entity_id: en, time: v + ':00' }); }, 600); }
};

const CSS = `
:host{--acc:${C.acc};--ok:${C.ok};--err:${C.err}}
ha-card{padding:16px;display:flex;flex-direction:column;gap:12px}
button{font:inherit;color:inherit;border:none;cursor:pointer;-webkit-tap-highlight-color:transparent}
button:disabled{opacity:.4;cursor:default}
.alert{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:12px;background:color-mix(in srgb,var(--c) 18%,transparent);border:1px solid var(--c);font-weight:600}
.alert ha-icon{color:var(--c);--mdc-icon-size:22px;flex:none}.alert span{flex:1}
.ab{background:var(--c);color:#fff;border-radius:10px;padding:6px 12px;font-weight:600}
.hero{display:flex;align-items:center;gap:12px}
.hl{flex:1;min-width:0}
.state{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:600}
.dot{width:10px;height:10px;border-radius:50%;flex:none}
.temp{font-size:52px;font-weight:300;line-height:1.1;font-variant-numeric:tabular-nums;cursor:pointer;white-space:nowrap}
.temp .u{font-size:22px;color:${C.sec};vertical-align:top;margin-left:2px;position:relative;top:8px}
.temp .tg{font-size:22px;color:${C.sec};margin-left:8px}
.eta{font-size:15px;font-weight:600;min-height:20px}.dim{color:${C.sec};font-weight:400}
.main{flex:none;min-width:128px;height:64px;border-radius:16px;font-size:19px;font-weight:700;background:var(--secondary-background-color)}
.main.go{background:var(--acc);color:#fff}.main.stop{background:var(--err);color:#fff}
.bar{height:8px;border-radius:4px;background:var(--secondary-background-color);overflow:hidden}
.bar div{height:100%;border-radius:4px;transition:width .6s}
.note{display:flex;gap:8px;align-items:flex-start;font-size:13px;color:${C.sec};line-height:1.35}
.note ha-icon{--mdc-icon-size:18px;flex:none}
.sect{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:${C.sec};margin-bottom:-4px}
.chips{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.chip{display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 4px;border-radius:12px;background:var(--secondary-background-color);font-weight:600;font-size:14px}
.chip span{font-size:12px;font-weight:400;color:${C.sec}}
.chip.sel{background:color-mix(in srgb,var(--acc) 22%,var(--card-background-color));box-shadow:inset 0 0 0 1.5px var(--acc)}
.chip.own{grid-column:1/-1;justify-content:center}
.steps{display:grid;grid-template-columns:1fr 1fr;gap:8px}.steps.one{grid-template-columns:1fr}
.step{background:var(--secondary-background-color);border-radius:12px;padding:8px 10px}
.sl{font-size:12px;color:${C.sec};text-align:center}
.sr{display:flex;align-items:center;justify-content:space-between;gap:6px}
.sr button{width:40px;height:40px;border-radius:10px;font-size:22px;background:var(--card-background-color)}
.sv{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums}
.foot{display:flex;align-items:center;gap:12px}
.light{display:flex;align-items:center;gap:6px;padding:8px 14px;border-radius:12px;background:var(--secondary-background-color);font-weight:600}
.light.lon{background:color-mix(in srgb,#ffca28 28%,var(--card-background-color));box-shadow:inset 0 0 0 1.5px #ffca28}
.light ha-icon{--mdc-icon-size:20px}
.meta{flex:1;text-align:right;font-size:13px;color:${C.sec}}
.seg{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:4px;border-radius:14px;background:var(--secondary-background-color)}
.sg{display:flex;flex-direction:column;align-items:center;gap:1px;padding:8px 6px;border-radius:10px;background:none}
.sg.sel{background:color-mix(in srgb,var(--acc) 18%,var(--card-background-color));box-shadow:inset 0 0 0 1.5px var(--acc)}
.sgt{font-weight:600;font-size:14px}.sgs{font-size:12px;color:${C.sec}}.sgs.son{color:var(--acc);font-weight:600}
.ph{display:flex;align-items:center;gap:12px}.ph>div{flex:1}
.tin{font:inherit;font-size:22px;font-weight:600;font-variant-numeric:tabular-nums;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:10px;padding:4px 8px;text-align:center;color-scheme:light dark;min-width:0;flex:1;max-width:170px;height:40px;box-sizing:border-box}
.tin:focus{outline:2px solid var(--acc);outline-offset:1px}
.days.pick .dt{font-size:12px;font-weight:400;color:${C.sec}}.days.pick .day.on .dn{color:var(--acc)}
.sum{display:flex;gap:8px;align-items:flex-start;font-size:13px;line-height:1.35}.sum ha-icon{--mdc-icon-size:18px;flex:none;color:${C.sec}}
.sum.warn ha-icon{color:${C.warn}}.sum.warn{color:${C.warn}}
.lnk{display:flex;align-items:center;gap:6px;align-self:flex-start;background:none;padding:2px 0;font-size:13px;font-weight:600;color:var(--acc)}.lnk ha-icon{--mdc-icon-size:16px}
.pt{font-size:16px;font-weight:600}.ps{font-size:13px;color:${C.sec}}
.tog{width:46px;height:28px;border-radius:14px;background:var(--disabled-color,#777);position:relative;flex:none}
.tog span{position:absolute;top:3px;left:3px;width:22px;height:22px;border-radius:50%;background:#fff;transition:left .2s}
.tog.ton{background:var(--acc)}.tog.ton span{left:21px}
.days{display:grid;grid-template-columns:repeat(7,1fr);gap:6px}
.days.off .day{opacity:.45}
.day{display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 2px;border-radius:12px;background:var(--secondary-background-color);min-width:0}
.day .dn{font-size:13px;font-weight:600}.day .dt{font-size:14px;font-weight:600;font-variant-numeric:tabular-nums}
.day .dp{font-size:11px;color:${C.sec};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;min-height:14px}
.day:not(.on) .dt{color:${C.sec};font-weight:400}
.day.on{background:color-mix(in srgb,var(--acc) 14%,var(--card-background-color))}
.day.today .dn{color:var(--acc)}
.day.next{box-shadow:inset 0 0 0 1.5px var(--acc)}
.day.sel{outline:2px solid var(--primary-text-color);outline-offset:1px}
.ed{display:flex;flex-direction:column;gap:10px;border-top:1px solid var(--divider-color);padding-top:12px}
.er{display:flex;align-items:center}.en{flex:1;font-size:15px;font-weight:600}
.dis{opacity:.45;pointer-events:none}
.hint{font-size:12px;color:${C.sec}}
ha-card{position:relative}
.askw{position:absolute;inset:0;z-index:2;display:flex;align-items:center;justify-content:center;padding:16px;border-radius:inherit;background:color-mix(in srgb,var(--card-background-color,#1c1c1c) 80%,transparent);backdrop-filter:blur(2px)}
.ask{display:flex;flex-direction:column;gap:12px;width:100%;max-width:420px;padding:16px;border-radius:16px;background:var(--card-background-color,#1c1c1c);border:1.5px solid var(--acc);box-shadow:0 8px 24px rgba(0,0,0,.45)}
.aq{display:flex;flex-direction:column;gap:4px;font-size:15px}.aq span{font-size:13px;color:${C.sec}}
.aa{display:grid;grid-template-columns:1fr 1fr;gap:8px}.aa .main{min-width:0;height:52px;font-size:17px}
.row{display:flex;align-items:center;gap:12px;width:100%;text-align:left;padding:10px 4px 2px;border-top:1px solid var(--divider-color);background:none;border-radius:0}
.row ha-icon{--mdc-icon-size:22px;color:${C.sec};flex:none}.rx{flex:1;min-width:0}.rt{font-weight:600;font-size:14px}.rs{font-size:13px;color:${C.sec}}
.back{display:flex;align-items:center;gap:2px;align-self:flex-start;background:none;padding:2px 8px 2px 0;font-weight:600;color:var(--acc)}
.back ha-icon{--mdc-icon-size:22px}
.sh{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:${C.sec};margin-top:4px}
.li{display:flex;align-items:center;gap:12px;padding:8px 0;border-top:1px solid var(--divider-color);cursor:pointer}
.li:first-of-type{border-top:none}
.li ha-icon{--mdc-icon-size:22px;color:${C.sec};flex:none}
.lk{flex:1;min-width:0}.lk div:first-child{font-size:14px}.lk .ls{font-size:12px;color:${C.sec}}
.lv{font-size:14px;font-weight:600;text-align:right;display:flex;align-items:center;gap:8px;font-variant-numeric:tabular-nums}
.ph3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.pc{background:var(--secondary-background-color);border-radius:12px;padding:8px 10px}
.pc .pn{font-size:12px;color:${C.sec}}.pc .pa{font-size:18px;font-weight:600;font-variant-numeric:tabular-nums}
.pc .pb{height:4px;border-radius:2px;background:var(--divider-color);margin-top:6px;overflow:hidden}.pc .pb div{height:100%;border-radius:2px}
.acts{display:flex;gap:8px;flex-wrap:wrap}
.btn{padding:8px 14px;border-radius:12px;background:var(--secondary-background-color);font-weight:600;display:flex;align-items:center;gap:6px}
.btn ha-icon{--mdc-icon-size:18px}
`;
customElements.define('sauna-card', SaunaCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'sauna-card', name: 'Sauna', description: 'Sauna – ovládání (mode: plan = týdenní plán)' });
