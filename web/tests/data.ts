import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { Layout, Places } from '../src/types';

// Same choice as vite.config.ts: the real data when both files exist, otherwise the fake fixture.
const real = resolve(import.meta.dirname, '../../data'), fake = resolve(import.meta.dirname, 'fixtures');
const files = ['layout.json', 'places.json'];
const dir = process.env.CAMPUS_DATA !== 'fixture' && files.every(f => existsSync(resolve(real, f))) ? real : fake;
const read = (d: string, f: string) => JSON.parse(readFileSync(resolve(d, f), 'utf8'));

export const usingFixture = dir === fake;
export const layout: Layout = read(dir, 'layout.json');
export const places: Places = read(dir, 'places.json');
export const fixtureLayout: Layout = read(fake, 'layout.json');
export const fixturePlaces: Places = read(fake, 'places.json');
