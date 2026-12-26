/** Keyboard and mouse. Reports held keys and look movement; ignores keys while the user types. */
const MOVES: Record<string, string> = {
  KeyW: 'forward', ArrowUp: 'forward', KeyS: 'back', ArrowDown: 'back', KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right',
  ShiftLeft: 'run', ShiftRight: 'run',
};

export const isTyping = (target: EventTarget | null) =>
  target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));

export interface InputEvents {
  look(dx: number, dy: number): void;
  zoom(delta: number): void;
  /** A click without dragging, in CSS pixels from the canvas corner. Null means the middle, while the mouse is locked. */
  click(point: { x: number; y: number } | null): void;
  bike(): void;
}

export class Input {
  private held = new Set<string>();
  private off = new AbortController();
  private drag: { x: number; y: number; far: boolean } | null = null;
  /** Last mouse position over the canvas, for the hover cursor. */
  hover: { x: number; y: number } | null = null;

  constructor(private canvas: HTMLCanvasElement, events: InputEvents) {
    const signal = this.off.signal;
    addEventListener('keydown', e => {
      if (e.ctrlKey || e.metaKey || e.altKey || isTyping(e.composedPath()[0] ?? null) || isTyping(document.activeElement)) return;
      const move = MOVES[e.code];
      if (move) {
        this.held.add(e.code);
        if (e.code.startsWith('Arrow')) e.preventDefault();
      } else if (e.code === 'KeyE' && !e.repeat) events.bike();
    }, { signal });
    addEventListener('keyup', e => {
      this.held.delete(e.code);
      // macOS sends no keyup for letters released while Command is down.
      if (e.key === 'Meta') this.held.clear();
    }, { signal });
    const release = () => { this.held.clear(); this.drag = null; };
    addEventListener('blur', release, { signal });
    addEventListener('focusin', e => { if (isTyping(e.target)) release(); }, { signal });

    canvas.addEventListener('pointerdown', e => {
      if (e.button) return;
      if (isTyping(document.activeElement)) (document.activeElement as HTMLElement).blur();
      this.drag = { x: e.clientX, y: e.clientY, far: false };
    }, { signal });
    addEventListener('pointermove', e => {
      if (this.locked) return events.look(e.movementX, e.movementY);
      const box = canvas.getBoundingClientRect();
      this.hover = e.target === canvas ? { x: e.clientX - box.left, y: e.clientY - box.top } : null;
      if (!this.drag) return;
      const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y;
      if (!this.drag.far && Math.hypot(dx, dy) < 5) return;
      this.drag = { x: e.clientX, y: e.clientY, far: true };
      events.look(dx, dy);
    }, { signal });
    addEventListener('pointerup', e => {
      const drag = this.drag;
      this.drag = null;
      if (!drag || drag.far) return;
      const box = canvas.getBoundingClientRect();
      events.click(this.locked && e.isTrusted ? null : { x: e.clientX - box.left, y: e.clientY - box.top });
    }, { signal });
    addEventListener('pointercancel', () => { this.drag = null; }, { signal });
    canvas.addEventListener('wheel', e => { e.preventDefault(); events.zoom(Math.sign(e.deltaY) * Math.min(1, Math.abs(e.deltaY) / 60)); }, { signal, passive: false });
  }

  get locked() { return document.pointerLockElement === this.canvas; }
  get dragging() { return this.drag?.far ?? false; }
  /** Dragging still works where pointer lock is refused. */
  lock() { try { Promise.resolve(this.canvas.requestPointerLock()).catch(() => {}); } catch { /* not supported */ } }
  unlock() { if (this.locked) document.exitPointerLock(); }

  private on(name: string) { for (const code of this.held) if (MOVES[code] === name) return 1; return 0; }
  get forward() { return this.on('forward') - this.on('back'); }
  get side() { return this.on('right') - this.on('left'); }
  get run() { return this.on('run') === 1; }

  dispose() { this.off.abort(); this.unlock(); }
}
