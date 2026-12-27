import type { Palette, Rgb } from './palette';

/** The picture itself: two close colours folded into each other, like cream in a slow dal. */

const VERTEX = `
attribute vec2 corner;
void main() { gl_Position = vec4(corner, 0.0, 1.0); }`;

const FRAGMENT = `
precision highp float;
uniform vec2 size;
uniform float time;
uniform vec3 deep;
uniform vec3 room;
uniform vec3 rich;
uniform vec3 cream;
uniform vec3 glow;
uniform vec3 light;        // where the light is, from the bottom left, and how strong
uniform sampler2D pushed;  // how far each spot has been stirred

float dots(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

// A random direction for each corner of a grid, blended in between: smooth, with no corners of its own.
vec2 way(vec2 cell) {
  float turn = 6.2831853 * dots(cell + 0.37);
  return vec2(cos(turn), sin(turn));
}

float noise(vec2 p) {
  vec2 cell = floor(p), at = fract(p);
  vec2 ease = at * at * at * (at * (at * 6.0 - 15.0) + 10.0);
  return mix(mix(dot(way(cell), at), dot(way(cell + vec2(1, 0)), at - vec2(1, 0)), ease.x),
             mix(dot(way(cell + vec2(0, 1)), at - vec2(0, 1)), dot(way(cell + vec2(1, 1)), at - vec2(1, 1)), ease.x), ease.y);
}

float flow(vec2 p) {
  return noise(p) + 0.4 * noise(p * 2.03 + 11.7);
}

void main() {
  vec2 uv = gl_FragCoord.xy / size;
  vec2 square = size / max(size.x, size.y);
  vec2 p = uv * square * 1.9 - (texture2D(pushed, uv).rg - 0.5) * 1.3;

  // Noise that bends noise: this is what makes folds instead of clouds.
  vec2 bend = vec2(flow(p + time * 0.04), flow(p + vec2(5.2, 1.3) - time * 0.03));
  float height = flow(p * vec2(0.8, 1.15) + 1.5 * bend + time * 0.02);

  // The height is cut into layers. Each is bright at its crest and falls away into shade, like poured batter.
  float layer = fract(height * 3.4 + 0.2);
  float crest = (1.0 - layer) * (1.0 - layer) * smoothstep(0.0, 0.035, layer);
  vec3 color = mix(deep, room, smoothstep(-0.6, 0.6, height));
  color = mix(color, rich, crest * 0.8);
  color = mix(color, cream, crest * crest * crest * smoothstep(0.0, 0.5, bend.x) * 0.55);

  float near = 1.0 - smoothstep(0.0, 0.42, distance(uv * square, light.xy * square));
  color = mix(color, glow, near * near * light.z);

  // A grain too fine to see stops smooth colours from showing as steps.
  color += (dots(gl_FragCoord.xy + time) - 0.5) / 128.0;
  gl_FragColor = vec4(color, 1.0);
}`;

export const GRID = { across: 48, down: 27 };

export interface Look extends Palette {
  time: number;
  glow: Rgb;
  light: Rgb;
}

export interface Painter {
  canvas: HTMLCanvasElement;
  paint: (look: Look, pushed: Uint8Array) => void;
}

/** Null when the device has no graphics chip to spare; the page then keeps its plain colour. */
export function createPainter(): Painter | null {
  const canvas = document.createElement('canvas');
  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false, failIfMajorPerformanceCaveat: true, powerPreference: 'low-power' });
  if (!gl) return null;

  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);

  // One triangle large enough to cover the whole picture.
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, 'corner');
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);

  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [setting, value] of [
    [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
    [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
    [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
  ] as const) {
    gl.texParameteri(gl.TEXTURE_2D, setting, value);
  }

  const spot = (name: string) => gl.getUniformLocation(program, name);
  const at = { size: spot('size'), time: spot('time'), deep: spot('deep'), room: spot('room'), rich: spot('rich'), cream: spot('cream'), glow: spot('glow'), light: spot('light') };

  return {
    canvas,
    paint(look, pushed) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, GRID.across, GRID.down, 0, gl.RGBA, gl.UNSIGNED_BYTE, pushed);
      gl.uniform2f(at.size, canvas.width, canvas.height);
      gl.uniform1f(at.time, look.time);
      gl.uniform3fv(at.deep, look.deep);
      gl.uniform3fv(at.room, look.room);
      gl.uniform3fv(at.rich, look.rich);
      gl.uniform3fv(at.cream, look.cream);
      gl.uniform3fv(at.glow, look.glow);
      gl.uniform3fv(at.light, look.light);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
