/** Draws the world, then darkens corners and the foot of things, where less light arrives (ambient occlusion). */
import { type Object3D, type PerspectiveCamera, type Scene, RenderPipeline, type Node, Vector2, type WebGPURenderer } from 'three/webgpu';
import { dot, exp, float, mix, pass, smoothstep, screenUV, uniform, vec2, vec3, vec4 } from 'three/tsl';
import GTAONode from 'three/addons/tsl/display/GTAONode.js';

type F = Node<'float'>;
type V2 = Node<'vec2'>;

export class View {
  private pipeline: RenderPipeline;
  private world;
  private ao: GTAONode;
  private texel = uniform(new Vector2(1, 1));
  private size = new Vector2();
  private plain;
  private shaded;
  private shading = true;

  constructor(private renderer: WebGPURenderer, private scene: Scene, private camera: PerspectiveCamera) {
    this.world = pass(scene, camera, { samples: 4 });
    const color = this.world.getTextureNode(), depth = this.world.getTextureNode('depth');
    const ao = this.ao = new GTAONode(depth as never, null as never, camera);
    ao.resolutionScale = 0.5;
    ao.radius.value = 1.6;
    ao.thickness.value = 1.6;
    ao.scale.value = 1.15;
    ao.samples.value = 12;
    const picture = (ao as unknown as { getTextureNode(): { sample(at: unknown): { r: F } } }).getTextureNode();
    const near = float(camera.near), end = float(camera.far);
    // Depth in metres, from the value in the depth buffer.
    const depthAt = (at: V2) => near.mul(end).div(end.sub((depth as unknown as { sample(at: unknown): { r: F } }).sample(at).r.mul(end.sub(near)))) as unknown as F;
    const here = depthAt(screenUV as unknown as V2).toVar();
    // Smooth the grain of the half-size picture, but not across the edges of things.
    let sum = float(0) as unknown as F, weight = float(1e-4) as unknown as F;
    for (const [x, y] of [[-1.5, -0.5], [0.5, -1.5], [1.5, 0.5], [-0.5, 1.5], [0, 0], [-2.6, 1.8], [2.6, -1.8], [1.8, 2.6], [-1.8, -2.6]]) {
      const at = screenUV.add(vec2(x, y).mul(this.texel)) as unknown as V2;
      const w = exp(depthAt(at).sub(here).abs().div(here.mul(0.02).add(0.05)).negate());
      sum = sum.add(picture.sample(at).r.mul(w)) as unknown as F;
      weight = weight.add(w) as unknown as F;
    }
    const open = mix(sum.div(weight), float(1), smoothstep(50, 130, here)) as unknown as F;
    // Direct sunlight reaches into corners, so bright places are darkened less. Light in corners has bounced off warm walls.
    const light = dot(color.rgb, vec3(0.2126, 0.7152, 0.0722)), strength = mix(float(1), float(0.55), smoothstep(0.1, 0.6, light));
    const dark = mix(float(1), open, strength);
    const tint = vec3(dark.pow(0.9), dark, dark.pow(1.06));
    this.plain = vec4(color.rgb, 1);
    this.shaded = vec4(color.rgb.mul(tint), 1);
    this.pipeline = new RenderPipeline(renderer, this.shaded as never);
  }

  /** Ambient occlusion on or off. */
  set occlusion(on: boolean) {
    if (on === this.shading) return;
    this.shading = on;
    this.pipeline.outputNode = (on ? this.shaded : this.plain) as never;
    this.pipeline.needsUpdate = true;
  }

  render() {
    this.renderer.getDrawingBufferSize(this.size);
    this.texel.value.set(1.6 / this.size.x, 1.6 / this.size.y);
    this.pipeline.render();
  }

  /** Prepares materials ahead of time, so that no frame has to wait for them. */
  async compile(object?: Object3D) {
    if (!object) return this.world.compileAsync(this.renderer);
    const before = this.renderer.getRenderTarget();
    this.renderer.setRenderTarget(this.world.renderTarget);
    const done = this.renderer.compileAsync(object, this.camera, this.scene);
    this.renderer.setRenderTarget(before);
    await done;
  }

  dispose() { this.ao.dispose(); this.pipeline.dispose(); this.world.dispose(); }
}
