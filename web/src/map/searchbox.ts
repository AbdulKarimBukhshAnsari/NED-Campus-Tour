/** The search field and its list, following the ARIA combobox pattern. */
import type { Places } from '../types';
import { h } from './dom';
import { shortName } from './names';
import { buildIndex, search, type Result } from './search';

const LABEL = { place: 'Place', task: 'Task', class: 'Class' };

export function searchBox(data: Places, buildingName: (id: string) => string, choose: (result: Result) => void) {
  const index = buildIndex(data);
  const input = h('input', {
    type: 'text', id: 'tour-search', 'data-testid': 'search-input', role: 'combobox', placeholder: 'What do you need?', 'aria-label': 'Search for a place, a task or a class code',
    'aria-autocomplete': 'list', 'aria-expanded': 'false', 'aria-controls': 'tour-results', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'search',
  });
  const wipe = h('button', { type: 'button', class: 'tour-icon', 'aria-label': 'Clear search', hidden: true }, icon('M6 6 18 18M18 6 6 18'));
  const message = h('p', { class: 'tour-message', 'data-testid': 'search-message', role: 'status' });
  const list = h('ul', { id: 'tour-results', role: 'listbox', 'aria-label': 'Search results' });
  const panel = h('div', { class: 'tour-results', hidden: true }, message, list);
  const element = h('div', { class: 'tour-search' }, h('div', { class: 'tour-field' }, icon('M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM15.5 15.5 20 20'), input, wipe), panel);
  let shown: Result[] = [], active = -1, sure = false;

  const mark = (i: number) => {
    active = i;
    [...list.children].forEach((o, n) => o.setAttribute('aria-selected', String(n === i)));
    if (i < 0) return input.removeAttribute('aria-activedescendant');
    input.setAttribute('aria-activedescendant', list.children[i].id);
    list.children[i].scrollIntoView({ block: 'nearest' });
  };
  const close = () => {
    panel.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    mark(-1);
  };
  const pick = (r: Result) => {
    input.value = '';
    wipe.hidden = true;
    close();
    input.blur();
    choose(r);
  };
  const update = () => {
    const { results, status } = search(index, input.value);
    shown = status === 'empty' ? index.tasks.slice(0, 6) : status === 'none' ? index.tasks.slice(0, 4) : results;
    // Enter may choose for the visitor only when there is one clear answer.
    sure = status === 'found' && (results.length === 1 || (results[0].score === 1000 && results[1].score < 1000));
    message.textContent = {
      empty: 'Common tasks', found: `${results.length} ${results.length === 1 ? 'result' : 'results'}`,
      none: 'Nothing found. Try one of these tasks.', code: "We don't know this code yet. Ask your department where the room is.",
    }[status];
    list.replaceChildren(...shown.map((r, i) => {
      const where = r.place.buildingId ? shortName(buildingName(r.place.buildingId)) : 'Location not confirmed';
      const detail = r.kind === 'task' ? `${r.place.name}${r.place.buildingId ? '' : `, ${where.toLowerCase()}`}` : where === r.title ? '' : where;
      const option = h('li', { id: `tour-option-${i}`, role: 'option', 'aria-selected': 'false', 'data-testid': 'search-result', 'data-kind': r.kind, 'data-place-id': r.placeId, 'data-task-id': r.task?.id },
        h('span', { class: 'tour-kind' }, r.kind === 'place' && r.place.type === 'food' ? 'Food' : LABEL[r.kind]), h('span', { class: 'tour-title' }, r.title), detail && h('span', { class: 'tour-detail' }, detail));
      option.addEventListener('click', () => pick(r));
      return option;
    }));
    list.hidden = !shown.length;
    wipe.hidden = !input.value;
    panel.hidden = false;
    panel.scrollTop = 0;
    input.setAttribute('aria-expanded', String(!!shown.length));
    mark(-1);
  };

  input.addEventListener('input', update);
  input.addEventListener('focus', update);
  input.addEventListener('click', () => { if (panel.hidden) update(); });
  input.addEventListener('blur', close);
  // Keep the focus in the field while the list is used, otherwise it would close before the click.
  panel.addEventListener('pointerdown', e => e.preventDefault());
  panel.addEventListener('mousedown', e => e.preventDefault());
  wipe.addEventListener('click', () => { input.value = ''; input.focus(); update(); });
  input.addEventListener('keydown', e => {
    if (e.isComposing) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (panel.hidden) update();
      if (shown.length) mark(e.key === 'ArrowDown' ? (active + 1) % shown.length : (active <= 0 ? shown.length : active) - 1);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (panel.hidden) return update();
      if (shown[active]) pick(shown[active]);
      else if (sure) pick(shown[0]);
      else if (shown.length) mark(0);
    } else if (e.key === 'Escape') {
      e.stopPropagation();
      if (panel.hidden) input.blur();
      close();
    }
  });
  return { element, close };
}

export function icon(d: string, box = '0 0 24 24') {
  const ns = 'http://www.w3.org/2000/svg', s = document.createElementNS(ns, 'svg'), p = document.createElementNS(ns, 'path');
  s.setAttribute('viewBox', box);
  s.setAttribute('aria-hidden', 'true');
  s.setAttribute('class', 'tour-glyph');
  p.setAttribute('d', d);
  s.append(p);
  return s;
}
