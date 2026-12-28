// A small WebGL sprite batcher: premultiplied alpha, additive blending, tint, white flash
// and the player-two recolour, all per sprite.

const VS = `
attribute vec2 p; attribute vec2 uv; attribute vec4 tint; attribute vec3 fx; attribute vec4 look;
uniform vec2 res;
varying vec2 vUv; varying vec4 vTint; varying vec3 vFx; varying vec4 vLook;
void main(){ vUv=uv; vTint=tint; vFx=fx; vLook=look; gl_Position=vec4(p.x/res.x*2.0-1.0, 1.0-p.y/res.y*2.0, 0.0, 1.0); }`;

const FS = `
precision mediump float;
uniform sampler2D tex;
varying vec2 vUv; varying vec4 vTint; varying vec3 vFx; varying vec4 vLook;
vec3 rgb2hsv(vec3 c){
  vec4 K=vec4(0.0,-1.0/3.0,2.0/3.0,-1.0);
  vec4 p=mix(vec4(c.bg,K.wz),vec4(c.gb,K.xy),step(c.b,c.g));
  vec4 q=mix(vec4(p.xyw,c.r),vec4(c.r,p.yzx),step(p.x,c.r));
  float d=q.x-min(q.w,q.y);
  return vec3(abs(q.z+(q.w-q.y)/(6.0*d+1.0e-4)), d/(q.x+1.0e-4), q.x);
}
vec3 hsv2rgb(vec3 c){
  vec3 p=abs(fract(c.xxx+vec3(1.0,2.0/3.0,1.0/3.0))*6.0-3.0);
  return c.z*mix(vec3(1.0),clamp(p-1.0,0.0,1.0),c.y);
}
void main(){
  vec4 c=texture2D(tex,vUv);
  if(vFx.y>0.5 && c.a>0.004){            // blue cloth takes the robe's colour (js/robes.js)
    vec3 col=c.rgb/c.a;
    vec3 h=rgb2hsv(col);
    float band=clamp((h.x-0.47)/0.03,0.0,1.0)*clamp((0.76-h.x)/0.03,0.0,1.0)*clamp((h.y-0.30)/0.15,0.0,1.0);
    vec3 n=hsv2rgb(vec3(fract(vLook.x+(h.x-0.625)*vLook.y+1.0),min(1.0,h.y*vLook.z),min(1.0,h.z*vLook.w)));
    c.rgb=mix(col,n,band)*c.a;
  }
  c.rgb=mix(c.rgb,vec3(c.a),vFx.z);
  c.rgb*=vTint.rgb;
  c*=vTint.a;
  c.a*=1.0-vFx.x;                          // additive share
  gl_FragColor=c;
}`;

const FLOATS = 15;       // x y u v r g b a add recolour flash + the robe's look (4)
const PLAIN = [0, 0, 0, 0];
const MAX = 1500;        // sprites per batch

export class GL {
  constructor(canvas) {
    this.canvas = canvas;
    const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
    if (!gl) throw new Error('This browser has WebGL turned off.');
    this.gl = gl;
    this.data = new Float32Array(MAX * 4 * FLOATS);
    this.n = 0;
    this.runs = [];          // [texture, first sprite, how many]: neighbours that share a texture are drawn together
    this.init();
  }

  init() {
    const gl = this.gl;
    const sh = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    gl.useProgram(prog);
    this.res = gl.getUniformLocation(prog, 'res');

    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, this.data.byteLength, gl.DYNAMIC_DRAW);
    const attr = (name, size, off) => {
      const loc = gl.getAttribLocation(prog, name);
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, size, gl.FLOAT, false, FLOATS * 4, off * 4);
    };
    attr('p', 2, 0); attr('uv', 2, 2); attr('tint', 4, 4); attr('fx', 3, 8); attr('look', 4, 11);

    const idx = new Uint16Array(MAX * 6);
    for (let i = 0; i < MAX; i++) idx.set([0, 1, 2, 2, 1, 3].map(v => v + i * 4), i * 6);
    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }

  // scale < 1 uploads a smaller copy (texture coordinates are fractions, so nothing else changes)
  texture(image, scale = 1) {
    const gl = this.gl;
    let src = image;
    if (scale !== 1) {
      src = document.createElement('canvas');
      src.width = Math.max(1, Math.round(image.width * scale));
      src.height = Math.max(1, Math.round(image.height * scale));
      src.getContext('2d').drawImage(image, 0, 0, src.width, src.height);
    }
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    if (src !== image) src.width = src.height = 0;
    return { t, w: image.width, h: image.height };
  }

  free(tex) { if (tex) this.gl.deleteTexture(tex.t); }

  begin() {
    const gl = this.gl;
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.uniform2f(this.res, this.canvas.width, this.canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
  }

  // source rectangle in image pixels, destination in canvas pixels
  // m = [a, b, c, d, px, py] optionally turns the corners about the point (px, py)
  // recolor = 0, or a robe's look [hue, keep, saturation, brightness]
  quad(tex, sx, sy, sw, sh, x, y, w, h, r, g, b, a, add, recolor, flash, m) {
    if (this.n >= MAX) this.flush();
    const run = this.runs[this.runs.length - 1];
    if (run && run[0] === tex) run[2]++; else this.runs.push([tex, this.n, 1]);
    const d = this.data;
    let o = this.n * 4 * FLOATS;
    const L = recolor || PLAIN, on = recolor ? 1 : 0;
    const u0 = sx / tex.w, v0 = sy / tex.h, u1 = (sx + sw) / tex.w, v1 = (sy + sh) / tex.h;
    for (let k = 0; k < 4; k++) {
      const right = k & 1, bottom = k >> 1;
      const X = right ? x + w : x, Y = bottom ? y + h : y;
      if (m) {
        const dx = X - m[4], dy = Y - m[5];
        d[o++] = m[4] + m[0] * dx + m[1] * dy; d[o++] = m[5] + m[2] * dx + m[3] * dy;
      } else { d[o++] = X; d[o++] = Y; }
      d[o++] = right ? u1 : u0; d[o++] = bottom ? v1 : v0;
      d[o++] = r; d[o++] = g; d[o++] = b; d[o++] = a;
      d[o++] = add; d[o++] = on; d[o++] = flash;
      d[o++] = L[0]; d[o++] = L[1]; d[o++] = L[2]; d[o++] = L[3];
    }
    this.n++;
  }

  flush() {
    if (!this.n) return;
    const gl = this.gl;
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.data.subarray(0, this.n * 4 * FLOATS));     // one upload, however many textures
    for (const [tex, first, count] of this.runs) {
      gl.bindTexture(gl.TEXTURE_2D, tex.t);
      gl.drawElements(gl.TRIANGLES, count * 6, gl.UNSIGNED_SHORT, first * 12);
    }
    this.n = 0; this.runs.length = 0;
  }
}
