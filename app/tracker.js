// Time tracking and reminder rules. No Electron here, so a whole day can be simulated in tests.
const DEFAULTS = {
  tags: ['工作', '学习', '阅读', '写作'],
  stand: {on: true, min: 50}, water: {on: true, min: 60},
};
const AWAY = 300;   // no input for this long: the running tag ends, and it counts as a real break
const SNOOZE = 600, GAP = 30;

const dayKey = ms => { const d = new Date(ms), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };

class Tracker {
  constructor(data = {}, tags = DEFAULTS.tags) {
    this.settings = {...structuredClone(DEFAULTS), tags: [...tags], ...data.settings};
    this.days = data.days || {};
    this.tag = null; this.last = null; this.pending = 0;
    const run = data.seg ? data.seg.sec : 0; this.sat = data.sat ?? run; this.dry = data.dry ?? run; // active seconds since the last break / drink
    this.due = {stand: 0, water: 0, ...data.due};       // extra seconds added by a snooze
    this.asking = null;
    this.seg = data.seg || null;           // the running stretch: {tag, start, end, sec}. Each start opens a new one
    this.held = !!(data.seg && data.held);  // paused by the user: the stretch and its reminders stand still until they go on
  }
  toJSON() { return {settings: this.settings, days: this.days, seg: this.seg, sat: this.sat, dry: this.dry, due: this.due, held: this.held}; }
  day(ms) { return this.days[dayKey(ms)] ||= {total: 0, tags: {}, stand: 0, water: 0}; }
  add(ms, s) { const d = this.day(ms); d.total += s; if (this.held) return; if (this.tag) d.tags[this.tag] = (d.tags[this.tag] || 0) + s; if (this.seg) { this.seg.sec += s; this.seg.end = ms; } }
  // Starting, switching and ending are up to the user. Quiet seconds so far (reading, say) still belong to the old tag.
  catchUp(ms) { // counts up to the moment of a click, which falls between two ticks
    if (this.last !== null && !this.paused && ms > this.last && ms - this.last < GAP * 1000) { this.pending += (ms - this.last) / 1000; this.last = ms; }
    this.commit();
  }
  hold(on, ms = this.last) { if (!this.seg) return; this.catchUp(ms); this.held = !!on; }
  setTag(name, ms = this.last) {
    this.catchUp(ms); this.close();
    this.tag = this.settings.tags.includes(name) ? name : null;
    if (this.tag) { this.seg = {tag: this.tag, start: ms, end: ms, sec: 0}; this.sat = this.dry = 0; this.due = {stand: 0, water: 0}; this.asking = null; } // both reminders count from this start
  }
  // Puts a finished stretch in the list of the day it ended.
  close() { const s = this.seg; this.seg = null; this.held = false; if (s && s.sec >= 1) (this.day(s.end).log ||= []).push(s); }
  // After a quick restart the stretch goes on; otherwise it is finished. A paused one waits.
  resume(quick) { if ((quick || this.held) && this.seg && this.settings.tags.includes(this.seg.tag)) this.tag = this.seg.tag; else { this.close(); this.sat = this.dry = 0; this.due = {stand: 0, water: 0}; } }

  commit() { const s = this.pending; this.pending = 0; if (s) { this.add(this.last, s); if (!this.held) { this.sat += s; this.dry += s; } } }

  // Call every second or so. Ends the tag (this.tag becomes null) after AWAY seconds without input. Returns 'stand', 'water', 'dismiss' or null.
  tick(ms, idle, locked = false) {
    const dt = this.last === null ? 0 : (ms - this.last) / 1000; this.last = ms;
    if (dt <= 0) return null;
    if (dt > GAP) idle = Math.max(idle, dt); // the Mac slept, or the app was not running
    if (locked || idle >= AWAY || dt > GAP) {
      this.pending = 0; this.paused = true;
      if (locked) this.away = (this.away || 0) + dt; else this.away = 0;
      if (idle >= AWAY || this.away >= AWAY) {
        if (!this.held) { this.close(); this.tag = null; }
        if (!this.held || this.asking === 'stand') { this.sat = 0; this.due.stand = 0; }
        if (this.asking === 'stand') { this.asking = null; this.day(ms).stand++; return 'dismiss'; }
      }
      return null;
    }
    this.away = 0; this.paused = false;
    // A pause is only added once input resumes, so walking away does not count as work.
    this.pending += dt;
    if (idle >= dt + 1) return null;
    this.commit();
    if (this.held) return null;
    for (const [k, v] of [['stand', this.sat], ['water', this.dry]]) {
      const c = this.settings[k];
      if (this.asking === k || this.asking === 'water') continue; // water may take over from an unanswered stand, which then comes back
      if (c.on && v >= c.min * 60 + this.due[k]) { this.asking = k; return k; }
    }
    return null;
  }
  answer(ms, kind, done) {
    if (this.asking === kind) this.asking = null;
    const v = kind === 'stand' ? 'sat' : 'dry';
    if (done) { this[v] = 0; this.due[kind] = 0; this.day(ms)[kind]++; }
    else this.due[kind] = Math.max(0, this[v] - this.settings[kind].min * 60) + SNOOZE;
  }
  addTag(name) { name = String(name).trim().slice(0, 40); if (!name || this.settings.tags.includes(name)) return false; this.settings.tags.push(name); return true; }
  removeTag(name) { this.settings.tags = this.settings.tags.filter(t => t !== name); if (this.tag === name) this.setTag(null); } // history is kept
  setReminder(kind, on, min) { const c = this.settings[kind]; if (!c) return; c.on = !!on; min = Math.round(+min); if (min >= 5 && min <= 240) c.min = min; this.due[kind] = 0; }
  summary(ms) {
    const d = structuredClone(this.day(ms)), sum = x => Object.values(x.tags).reduce((a, b) => a + b, 0), week = [];
    for (let i = 6; i >= 0; i--) { const t = new Date(ms); t.setHours(12, 0, 0, 0); t.setDate(t.getDate() - i); const k = dayKey(+t), x = this.days[k]; week.push({day: k, tagged: x ? sum(x) : 0, total: x ? x.total : 0}); }
    // Seconds not yet confirmed by new input are shown, and taken back if the user turns out to be away.
    d.total += this.pending; const live = this.held ? 0 : this.pending; if (this.tag) d.tags[this.tag] = (d.tags[this.tag] || 0) + live;
    week[6].total = d.total; week[6].tagged = sum(d);
    const seg = this.seg && this.tag ? {...this.seg, sec: this.seg.sec + live} : null;
    return {tag: this.tag, held: this.held, seg, log: d.log || [], running: !this.paused, settings: this.settings, today: {...d, tagged: sum(d)}, week};
  }
}
module.exports = {Tracker, dayKey};
