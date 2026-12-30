/**
 * Keeps the picture smooth on slow machines. Whenever frames have been slow for a moment it takes one step down.
 * If even all steps together do not help, the browser or a power-saving mode is holding the frame rate, not our work:
 * then everything is put back. After a long smooth stretch it tries one step up again, each time more rarely.
 */
const SLOW = 1000 / 50, FAST = 1000 / 57, WATCH = 900, SMOOTH = 45_000;

export interface Step { down(): void; up(): void }

export class Quality {
  /** Steps taken so far. */
  level = 0;
  private spent = 0;
  private frames = 0;
  /** The time of a frame before the first step down. */
  private first = 0;
  private rest = 1500;
  private smooth = 0;
  private patience = SMOOTH;
  private tried = false;

  constructor(private steps: Step[]) {}

  frame(gap: number) {
    // Pauses and single hiccups, such as a model arriving, say nothing about speed.
    if (gap > 250) return;
    if (this.rest > 0) { this.rest -= gap; return; }
    this.spent += gap;
    this.frames++;
    if (this.spent < WATCH) return;
    const average = this.spent / this.frames, time = this.spent;
    this.spent = this.frames = 0;
    if (average > SLOW) {
      this.smooth = 0;
      if (this.tried) { this.patience *= 2; this.tried = false; }
      if (!this.level) this.first = average;
      if (this.level < this.steps.length) {
        this.steps[this.level++].down();
        this.rest = 250;
      } else if (this.first && average > this.first * 0.88) {
        while (this.level) this.steps[--this.level].up();
        this.first = 0;
        this.rest = 180_000;
      }
      return;
    }
    this.smooth = average < FAST ? this.smooth + time : 0;
    if (this.level && this.smooth > this.patience) {
      this.steps[--this.level].up();
      this.smooth = 0;
      this.tried = true;
      this.rest = 250;
    }
  }

  /** Forget what was measured, for example while the page was hidden or models were loading. */
  reset() { this.spent = this.frames = this.smooth = 0; this.rest = Math.max(this.rest, 800); }
}
