/** Search over places, aliases, tasks and class codes. Pure functions: no DOM. */
import type { Place, Places, Task } from '../types';

export type Kind = 'place' | 'task' | 'class';
export interface Result { kind: Kind; id: string; placeId: string; title: string; task?: Task; place: Place; score: number }
export interface Answer {
  results: Result[];
  /** `code`: looks like a class code that is not in the data. `none`: nothing matched. */
  status: 'empty' | 'found' | 'code' | 'none';
}
interface Term { compact: string; words: string[]; title: boolean }
interface Entry { result: Omit<Result, 'score'>; terms: Term[]; words: string[]; order: number }
export interface SearchIndex { entries: Entry[]; tasks: Result[] }

/** Lower-case words. Hyphens count as spaces, and "J-1" or "j 1" becomes "j1". */
export function words(text: string): string[] {
  const list = text.normalize('NFKD').replace(/[\u0300-\u036f'’`]/g, '').replace(/&/g, ' and ').toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const out: string[] = [];
  for (const w of list) {
    const before = out.at(-1);
    if (/^\d{1,3}[a-z]?$/.test(w) && before && /^[a-z]{1,4}$/.test(before)) out[out.length - 1] = before + w;
    else out.push(w);
  }
  return out;
}

// Small words in English and Roman Urdu that say nothing about the place.
const FILLER = new Set(('a an and the of for to in at on is are do does i my me we how where what which can get need want find go please '
  + 'ka ki ke ko se mein main hai hain ho hota hoti kahan kidhar kaise kya mera meri mujhe chahiye milega milta milti karna karni hoga par').split(' '));

const EAT_WORDS = 'food canteen cafeteria khana lunch';

export function buildIndex({ places, tasks }: Places): SearchIndex {
  const byId = new Map(places.map(p => [p.id, p]));
  const entry = (result: Omit<Result, 'score'>, title: string, others: string[], order: number): Entry => {
    const terms = [title, ...others].map((text, i) => { const w = words(text); return { compact: w.join(''), words: w, title: i === 0 }; }).filter(t => t.compact);
    return { result, terms, words: [...new Set(terms.flatMap(t => t.words))], order };
  };
  const entries: Entry[] = [], suggestions: Result[] = [];
  tasks.forEach((task, i) => {
    const place = byId.get(task.placeId);
    if (!place) return;
    const result = { kind: 'task' as const, id: task.id, placeId: place.id, title: task.title, task, place };
    suggestions.push({ ...result, score: 0 });
    entries.push(entry(result, task.title, task.keywords, i));
  });
  places.forEach((place, i) => {
    const kind = place.type === 'classroom' ? 'class' : 'place';
    // Every place to eat is found by the usual words, also when nobody wrote them as an alias.
    const others = place.type === 'food' ? [...place.aliases, EAT_WORDS] : place.aliases;
    entries.push(entry({ kind, id: place.id, placeId: place.id, title: place.name, place }, place.name, others, i));
  });
  return { entries, tasks: suggestions };
}

const isCode = (compact: string) => /^[a-z]{1,4}\d{1,3}[a-z]?$/.test(compact);

export function search(index: SearchIndex, query: string, limit = 12): Answer {
  const all = words(query), compact = all.join('');
  if (!compact) return { results: [], status: 'empty' };
  const useful = all.filter(w => !FILLER.has(w)), asked = useful.length ? useful : all;
  const rank = (score: (e: Entry) => number) => index.entries
    .map(e => ({ e, score: score(e) })).filter(r => r.score > 0)
    .sort((a, b) => b.score - a.score || KINDS[a.e.result.kind] - KINDS[b.e.result.kind] || a.e.order - b.e.order)
    .slice(0, limit).map(({ e, score }) => ({ ...e.result, score }));

  // An unknown class code must not lead to a building with a similar code.
  const known = (code: string) => index.entries.some(e => e.terms.some(t => t.compact === code || t.words.includes(code)));
  if ([compact, ...asked].some(w => isCode(w) && !known(w))) return { results: [], status: 'code' };

  let results = rank(e => direct(e, compact, asked));
  if (!results.length) results = rank(e => typo(e, compact, asked));
  // Whole sentences: accept entries that match at least half of the useful words.
  if (!results.length && asked.length > 1) results = rank(e => partly(e, asked));
  return { results, status: results.length ? 'found' : 'none' };
}

const KINDS: Record<Kind, number> = { class: 0, task: 1, place: 2 };
/** Shorter names win inside one level, since they match more completely. */
const close = (term: string, compact: string) => Math.max(0, 40 - Math.abs(term.length - compact.length));

function direct(e: Entry, compact: string, asked: string[]): number {
  let best = 0;
  for (const t of e.terms) {
    const near = close(t.compact, compact) + (t.title ? 5 : 0);
    if (t.compact === compact) best = Math.max(best, 1000);
    else if (t.compact.startsWith(compact)) best = Math.max(best, 800 + near);
    else if (asked.every(w => t.words.includes(w))) best = Math.max(best, 700 + near);
    else if (asked.every(w => t.words.some(x => x.startsWith(w)))) best = Math.max(best, 600 + near);
    else if (compact.length > 3 && t.compact.includes(compact)) best = Math.max(best, 300 + near);
  }
  if (best < 500 && asked.every(w => e.words.some(x => x.startsWith(w)))) best = 400;
  return best;
}

function typo(e: Entry, compact: string, asked: string[]): number {
  let best = 0;
  for (const t of e.terms) {
    const d = slip(compact, t.compact);
    if (d < Infinity) best = Math.max(best, 200 - d * 20);
  }
  let sum = 0;
  for (const w of asked) {
    const d = Math.min(...e.words.map(x => (x.startsWith(w) ? 0 : slip(w, x))));
    if (d === Infinity) return best;
    sum += d;
  }
  return Math.max(best, 150 - sum * 20, 1);
}

function partly(e: Entry, asked: string[]): number {
  const hits = asked.filter(w => w.length > 2 && e.words.some(x => x === w || (w.length > 3 && x.startsWith(w)) || slip(w, x) < Infinity)).length;
  return hits * 2 >= asked.length ? hits : 0;
}

/** Number of typing slips (missing, extra, wrong or swapped letter), or Infinity when it is too many for the length. */
function slip(a: string, b: string): number {
  const allowed = a.length < 4 || /\d/.test(a) ? 0 : a.length < 8 ? 1 : 2;
  if (!allowed || Math.abs(a.length - b.length) > allowed) return a === b ? 0 : Infinity;
  let two: number[] = [], one = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(one[j] + 1, row[j - 1] + 1, one[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], two[j - 2] + 1);
    }
    two = one;
    one = row;
  }
  return one[b.length] <= allowed ? one[b.length] : Infinity;
}
