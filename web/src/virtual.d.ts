declare module 'virtual:campus' {
  export const layout: import('./types').Layout;
  export const places: import('./types').Places;
  /** True when the app is showing the fake test campus. */
  export const fixture: boolean;
  /** Names of the .glb files in public/models at build time, without the extension. */
  export const models: string[];
}
