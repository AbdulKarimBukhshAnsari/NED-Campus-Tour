/**
 * Keeps the picture smooth on slow machines. When frames have been slow for a while it takes one step down.
 * A step that does not help is taken back: the browser or a power-saving mode is then holding the frame rate, not our work.
 */
const SLOW = 1000 / 45, WATCH = 2500;

export interface Step { down(): void; up(): void }

export class Quality {
  /** Steps taken so far. */
  level = 0;
  private spent = 0;
  private frames = 0;
  private before = 0;
  private rest = 4000;

  constructor(private steps: Step[]) {}

  frame(gap: number) {
    // Pauses and single hiccups, such as a model arriving, say nothing about speed.
    if (gap > 250) return;
    if (this.rest > 0) { this.rest -= gap; return; }
    this.spent += gap;
    this.frames++;
    if (this.spent < WATCH) return;
    const average = this.spent / this.frames;
    this.spent = this.frames = 0;
    if (this.before) {
      const helped = average < this.before * 0.94;
      this.before = 0;
      if (!helped) { this.steps[--this.level].up(); this.rest = 30_000; return; }
    }
    if (average > SLOW && this.level < this.steps.length) {
      this.before = average;
      this.steps[this.level++].down();
      this.rest = 500;
    }
  }

  /** Forget what was measured, for example while the page was hidden or models were loading. */
  reset() { this.spent = this.frames = this.before = 0; this.rest = 2000; }
}
