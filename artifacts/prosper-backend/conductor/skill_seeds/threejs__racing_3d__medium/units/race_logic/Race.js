// Laps, positions, countdown and results. Pure logic over cars: no rendering.
//
// Progress is distance travelled along the spline in index units (`total`): forward steps add, backward steps
// subtract, and a jump of more than a quarter of the track (a shortcut across the infield) is ignored, so a lap
// cannot be cut. The grid sits just behind the line (total < 0); lap k is complete when total >= k * N.
export class Race {
  constructor(track, cars, { laps = 3, countdown = 0.5 } = {}) {
    Object.assign(this, { track, cars, laps, step: countdown });
    this.reset();
  }

  reset() {
    this.time = 0; this.phase = 'countdown'; this.cd = 3 * this.step + this.step; this.over = false; this.results = []; this.lastCall = 4;
    for (const c of this.cars) { c.total = c.index - this.track.N; c._prevIndex = c.index; c.lap = 0; c.lapStart = 0; c.bestLap = Infinity; c.finished = false; c.progress = c.total / this.track.N; }
  }

  update(dt, onEvent = () => {}) {
    if (this.phase === 'countdown') {
      this.cd -= dt;
      const n = Math.ceil(this.cd / this.step) - 1;                      // 3, 2, 1, 0 (GO)
      if (n < this.lastCall && n >= 0) { this.lastCall = n; onEvent(n === 0 ? 'go' : 'count', n); }
      if (this.cd <= 0) { this.phase = 'racing'; this.time = 0; }
      return;
    }
    if (this.phase !== 'racing') return;
    this.time += dt;
    const N = this.track.N;
    for (const c of this.cars) {
      let d = c.index - c._prevIndex; c._prevIndex = c.index;
      if (d > N / 2) d -= N; else if (d < -N / 2) d += N;
      if (Math.abs(d) < N / 4) c.total += d;
      c.progress = c.total / N;
      if (c.finished) continue;
      const lap = Math.max(0, Math.floor(c.total / N));
      if (lap > c.lap) {
        const lapTime = this.time - c.lapStart; c.lapStart = this.time; c.lap = lap;
        if (lapTime < c.bestLap) c.bestLap = lapTime;
        onEvent('lap', c, lapTime);
        if (c.lap >= this.laps) { c.finished = true; c.finishTime = this.time; this.results.push(c); onEvent('finish', c); }
      }
    }
    const humans = this.cars.filter((c) => c.player);
    if (this.cars.every((c) => c.finished) || (humans.length && humans.every((c) => c.finished) && this.time - Math.max(...humans.map((c) => c.finishTime)) > 6)) { this.phase = 'finished'; this.over = true; }
  }

  position(car) {
    return 1 + this.cars.filter((c) => c !== car && (c.finished && !car.finished ? true : c.finished && car.finished ? c.finishTime < car.finishTime : !c.finished && !car.finished && c.progress > car.progress)).length;
  }
  standings() { return [...this.cars].sort((a, b) => this.position(a) - this.position(b)); }
}
