import { existsSync, mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { resolve, sep } from 'node:path';
import { defineConfig, type Plugin } from 'vite';

const dataDir = resolve(import.meta.dirname, '../data');
const fixtureDir = resolve(import.meta.dirname, 'tests/fixtures');
const modelDir = resolve(import.meta.dirname, 'public/models');

function readPair(dir: string): [string, string] {
  return ['layout.json', 'places.json'].map(f => JSON.stringify(JSON.parse(readFileSync(resolve(dir, f), 'utf8')))) as [string, string];
}

/**
 * `virtual:campus` holds the data and the list of models that exist, so the app never asks for a missing file.
 * Uses ../data when both files are there and valid, otherwise the fake fixture. CAMPUS_DATA=fixture forces the fixture.
 */
function campusData(): Plugin {
  const id = '\0virtual:campus';
  return {
    name: 'campus-data',
    resolveId: s => (s === 'virtual:campus' ? id : undefined),
    load(s) {
      if (s !== id) return;
      let fixture = process.env.CAMPUS_DATA === 'fixture' || !existsSync(resolve(dataDir, 'layout.json')) || !existsSync(resolve(dataDir, 'places.json'));
      let pair: [string, string] | undefined;
      if (!fixture) {
        try { pair = readPair(dataDir); } catch (e) { fixture = true; this.warn(`data/ is not valid JSON: ${(e as Error).message}`); }
      }
      if (fixture) this.warn('Using the FAKE fixture campus from tests/fixtures.');
      pair ??= readPair(fixtureDir);
      const models = fixture || !existsSync(modelDir) ? []
        : readdirSync(modelDir).filter(f => f.endsWith('.glb')).map(f => f.slice(0, -4));
      return `export const layout = JSON.parse(${JSON.stringify(pair[0])});
export const places = JSON.parse(${JSON.stringify(pair[1])});
export const fixture = ${fixture};
export const models = ${JSON.stringify(models)};`;
    },
    configureServer(server) {
      mkdirSync(modelDir, { recursive: true });
      server.watcher.add([dataDir, modelDir]);
      server.watcher.on('all', (_e, path) => {
        if (!path.startsWith(dataDir + sep) && !path.startsWith(modelDir + sep)) return;
        const mod = server.moduleGraph.getModuleById(id);
        if (mod) server.moduleGraph.invalidateModule(mod);
        server.ws.send({ type: 'full-reload' });
      });
    },
  };
}

export default defineConfig(({ mode }) => ({
  base: './',
  plugins: [campusData()],
  server: { host: '127.0.0.1', port: 5199, fs: { allow: ['..'] } },
  preview: { host: '127.0.0.1', port: 5198 },
  build: { target: 'es2022', chunkSizeWarningLimit: 2000, emptyOutDir: true, outDir: mode === 'test' ? '.tmp/test-app' : 'dist' },
}));
