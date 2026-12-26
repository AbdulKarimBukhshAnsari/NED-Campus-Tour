import './daytime.css';
import { SKY_MODES, type SkyMode } from './sky';

const KEY = 'ned-tour-daytime';
const NAMES: Record<SkyMode, string> = { morning: 'Morning', noon: 'Noon', golden: 'Golden hour', sunset: 'Sunset', night: 'Night', live: 'Live (Karachi)' };

/** The last choice on this device. Morning at first, so that nobody starts in the dark. */
export function savedMode(): SkyMode {
  try {
    const saved = localStorage.getItem(KEY) as SkyMode;
    if (SKY_MODES.includes(saved)) return saved;
  } catch { /* Storage can be switched off; then nothing is remembered. */ }
  return 'morning';
}

const SUN = '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M18.7 5.3l-1.4 1.4M6.7 17.3l-1.4 1.4"/>';
const LOW = '<path d="M2.5 18h19M6.5 14a5.5 5.5 0 0 1 11 0M12 3v3M3.8 7.3l2 1.6M20.2 7.3l-2 1.6"/>';
const MOON = '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>';
const CLOCK = '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>';
const ICONS: Record<SkyMode, string> = { morning: SUN, noon: SUN, golden: LOW, sunset: LOW, night: MOON, live: CLOCK };

/** A small native list, so that keys and screen readers work as people expect. */
export function mountDaytime(container: HTMLElement, mode: SkyMode, change: (mode: SkyMode) => void) {
  const box = document.createElement('div');
  box.className = 'daytime';
  box.innerHTML = `<svg class="daytime-sun" viewBox="0 0 24 24" aria-hidden="true"></svg><select data-testid="time-of-day" aria-label="Time of day" title="Time of day">${
    SKY_MODES.map(m => `<option value="${m}">${NAMES[m]}</option>`).join('')}</select><svg class="daytime-more" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4"/></svg>`;
  const icon = box.querySelector('svg')!, list = box.querySelector('select')!;
  const show = (m: SkyMode) => { icon.innerHTML = ICONS[m]; };
  list.value = mode;
  show(mode);
  list.onchange = () => {
    const m = list.value as SkyMode;
    show(m);
    try { localStorage.setItem(KEY, m); } catch { /* not remembered */ }
    change(m);
  };
  container.append(box);
  return () => box.remove();
}
