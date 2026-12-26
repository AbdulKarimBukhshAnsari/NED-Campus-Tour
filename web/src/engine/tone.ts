/** From light to screen: a filmic curve with a little more contrast than plain AgX, and the muted colours of a photo. */
import { CustomToneMapping, type Node, Vector3, type WebGPURenderer } from 'three/webgpu';
import { agxToneMapping, clamp, dot, Fn, mix, pow, renderGroup, uniform, vec3 } from 'three/tsl';

/** The eye gets used to coloured light, but only partly. */
const balance = uniform(new Vector3(1, 1, 1)).setGroup(renderGroup) as unknown as Node<'vec3'> & { value: Vector3 };

const film = Fn(([color, exposure]: [Node<'vec3'>, Node<'float'>]) => {
  const c = pow(agxToneMapping(color.mul(balance), exposure) as Node<'vec3'>, vec3(1.36)).toVar();
  return clamp(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 0.97), 0, 1);
}) as unknown as (color: unknown, exposure: unknown) => unknown;

/** Multiply by this to give something the same brightness on the screen at every time of day, such as signs and the route. */
export const steady = uniform(new Vector3(1, 1, 1)).setGroup(renderGroup) as unknown as Node<'vec3'> & { value: Vector3 };

/** `light` is the average colour of the light. */
export function setExposure(renderer: WebGPURenderer, exposure: number, light: readonly number[]) {
  renderer.toneMappingExposure = exposure;
  const grey = light[0] * 0.2126 + light[1] * 0.7152 + light[2] * 0.0722, b = balance.value;
  b.set(...(light.map(c => Math.min(2, (grey / Math.max(c, 1e-6)) ** 0.24)) as [number, number, number]));
  steady.value.set(2.6 / exposure / b.x, 2.6 / exposure / b.y, 2.6 / exposure / b.z);
}

export function useFilm(renderer: WebGPURenderer) {
  const library = (renderer as unknown as { library: { addToneMapping(f: unknown, id: number): void; getToneMappingFunction(id: number): unknown } }).library;
  if (!library.getToneMappingFunction(CustomToneMapping)) library.addToneMapping(film, CustomToneMapping);
  renderer.toneMapping = CustomToneMapping;
}
