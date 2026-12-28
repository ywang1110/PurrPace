// Time tracking and reminder rules. No Electron here, so a whole day can be simulated in tests.
const DEFAULTS = {
  tags: ['工作', '学习', '阅读', '写作'],
  stand: {on: true, min: 50}, water: {on: true, min: 60},
};
const AWAY = 300;   // no input for this long: the running tag ends, and it counts as a real break
const SNOOZE = 600, GAP = 30;

const dayKey = ms => { const d = new Date(ms), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };

class Tracker {
  constructor(data = {}) {
    this.settings = {...structuredClone(DEFAULTS), ...data.settings};
    this.days = data.days || {};
    this.tag = null; this.last = null; this.pending = 0;
    this.sat = 0; this.dry = 0;            // active seconds since the last break / drink
    this.due = {stand: 0, water: 0};       // extra seconds added by a snooze
    this.asking = null;
  }
  toJSON() { return {settings: this.settings, days: this.days}; }
  day(ms) { return this.days[dayKey(ms)] ||= {total: 0, tags: {}, stand: 0, water: 0}; }
  add(ms, s) { const d = this.day(ms); d.total += s; if (this.tag) d.tags[this.tag] = (d.tags[this.tag] || 0) + s; }
  // Starting, switching and ending are up to the user. Quiet seconds so far (reading, say) still belong to the old tag.
  setTag(name) { this.commit(); this.tag = this.settings.tags.includes(name) ? name : null; }

  commit() { const s = this.pending; this.pending = 0; if (s) { this.add(this.last, s); this.sat += s; this.dry += s; } }

  // Call every second or so. Ends the tag (this.tag becomes null) after AWAY seconds without input. Returns 'stand', 'water', 'dismiss' or null.
  tick(ms, idle, locked = false) {
    const dt = this.last === null ? 0 : (ms - this.last) / 1000; this.last = ms;
    if (dt <= 0) return null;
    if (dt > GAP) idle = Math.max(idle, dt); // the Mac slept, or the app was not running
    if (locked || idle >= AWAY || dt > GAP) {
      this.pending = 0; this.paused = true;
      if (locked) this.away = (this.away || 0) + dt; else this.away = 0;
      if (idle >= AWAY || this.away >= AWAY) {
        this.tag = null;
        this.sat = 0; this.due.stand = 0;
        if (this.asking === 'stand') { this.asking = null; this.day(ms).stand++; return 'dismiss'; }
      }
      return null;
    }
    this.away = 0; this.paused = false;
    // A pause is only added once input resumes, so walking away does not count as work.
    this.pending += dt;
    if (idle >= dt + 1) return null;
    this.commit();
    if (this.asking) return null;
    for (const [k, v] of [['stand', this.sat], ['water', this.dry]]) {
      const c = this.settings[k];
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
    d.total += this.pending; if (this.tag) d.tags[this.tag] = (d.tags[this.tag] || 0) + this.pending;
    week[6].total = d.total; week[6].tagged = sum(d);
    return {tag: this.tag, running: !this.paused, settings: this.settings, today: {...d, tagged: sum(d)}, week};
  }
}
module.exports = {Tracker, dayKey};
