// Draws a picture that can break into blocks, fly somewhere else and rebuild there as a second picture.
// Plain WebGL2, no library. Blocks(canvas, [first, second]) returns {draw(view)}, or null when the browser can't do it.
window.Blocks = (canvas, pictures) => {
  const gl = canvas.getContext('webgl2', {antialias: true, alpha: true, premultipliedAlpha: true});
  if (!gl) return null;
  const COLS = 30, ROWS = 17;
  const VERTEX = `#version 300 es
  precision highp float;
  layout(location=0) in vec3 corner; layout(location=1) in vec3 normal; layout(location=2) in vec3 tile; // column, row, random
  uniform vec2 size, grid, focus; uniform vec4 from, to; // x, y, width, height in pixels
  uniform float move, lift, zoom, ratio, down;
  out vec2 vUv; out float vLight, vNew;
  vec3 turn(vec3 p, float a){float c = cos(a), s = sin(a); return vec3(p.x*c - p.y*s, p.x*s + p.y*c, p.z);}
  void main(){
    vec2 cell = (tile.xy + .5)/grid;
    float r = tile.z*6.283, late = (down > .5 ? cell.y : 1. - cell.y)*.26 + tile.z*.26, e = clamp((move - late)/.48, 0., 1.);
    e = e*e*(3. - 2.*e);
    float air = sin(e*3.14159);
    vec4 place = mix(from, to, e);
    vec2 one = place.zw/grid;
    float depth = min(one.x, one.y);
    vec3 q = corner*vec3(one, depth)*(1. - .28*air), n = normal;
    if (e > 0. && e < 1.) {
      float a = air*(1.2 + 2.2*tile.z)*(tile.z > .5 ? 1. : -1.), b = air*(.8 + 1.4*fract(tile.z*7.));
      q = turn(q, a*.6).yzx; q = turn(q, b).zxy; n = turn(n, a*.6).yzx; n = turn(n, b).zxy;
    }
    vec2 centre = place.xy + cell*place.zw + vec2(cos(r), .8*sin(r))*lift*air*(.25 + .75*fract(tile.z*13.));
    vec2 px = centre + q.xy;
    gl_Position = vec4(px.x/size.x*2. - 1., 1. - px.y/size.y*2., -(q.z + air*200.*tile.z)/900., 1.);
    // Fill the rectangle like CSS object-fit: cover
    float shape = place.z/place.w;
    vec2 part = vec2(min(1., shape/ratio), min(1., ratio/shape))/mix(zoom, 1., e), start = (1. - part)*focus;
    vUv = start + (cell + corner.xy/grid)*part;
    vLight = mix(1., .42 + .75*max(dot(n, normalize(vec3(-.35, -.6, .75))), 0.), smoothstep(0., .25, air));
    vNew = smoothstep(.25, .75, e);
  }`;
  const FRAGMENT = `#version 300 es
  precision highp float;
  uniform sampler2D first, second; uniform float change; in vec2 vUv; in float vLight, vNew; out vec4 colour;
  void main(){vec3 a = texture(first, vUv).rgb, b = texture(second, vUv).rgb; colour = vec4(mix(a, b, change < 0. ? vNew : change)*vLight, 1.);}`;
  const program = gl.createProgram();
  for (const [type, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(program, s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  }
  gl.linkProgram(program); gl.useProgram(program);

  // One cube, front face (+z, towards the viewer) first, so the flat picture needs only the first six corners.
  const cube = [];
  for (const [n, u, v] of [[[0,0,1],[1,0,0],[0,1,0]], [[0,0,-1],[1,0,0],[0,1,0]], [[1,0,0],[0,1,0],[0,0,1]], [[-1,0,0],[0,1,0],[0,0,1]], [[0,1,0],[1,0,0],[0,0,1]], [[0,-1,0],[1,0,0],[0,0,1]]])
    for (const [a, b] of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]]) cube.push(...[0,1,2].map(i => (n[i] + u[i]*a + v[i]*b)/2), ...n);
  const tiles = [0, 0, 0]; let seed = 11; // the first tile is the whole picture in one piece
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {seed = seed*16807 % 2147483647; tiles.push(x, y, seed/2147483647)}
  const attribute = (i, count, stride, offset, each) => {gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, count, gl.FLOAT, false, stride, offset); gl.vertexAttribDivisor(i, each)};
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(cube), gl.STATIC_DRAW);
  attribute(0, 3, 24, 0, 0); attribute(1, 3, 24, 12, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(tiles), gl.STATIC_DRAW);
  const sharp = gl.getExtension('EXT_texture_filter_anisotropic');
  pictures.forEach((p, i) => {
    gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, p); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, w, gl.CLAMP_TO_EDGE);
    if (sharp) gl.texParameterf(gl.TEXTURE_2D, sharp.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  });
  const at = Object.fromEntries(['size', 'grid', 'focus', 'from', 'to', 'move', 'lift', 'zoom', 'ratio', 'down', 'first', 'second', 'change'].map(u => [u, gl.getUniformLocation(program, u)]));
  gl.uniform1i(at.first, 0); gl.uniform1i(at.second, 1); gl.uniform1f(at.ratio, pictures[0].naturalWidth/pictures[0].naturalHeight);
  gl.enable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);

  return {draw({width, height, from, to = from, move = 0, lift = 0, zoom = 1, focus = [.5, .5], change = 0, down = false, light = false}) {
    const dpr = light ? 1 : Math.min(2, devicePixelRatio || 1), w = Math.round(width*dpr), h = Math.round(height*dpr);
    if (canvas.width !== w || canvas.height !== h) {canvas.width = w; canvas.height = h}
    gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const still = move <= 0 || move >= 1;
    gl.uniform2f(at.size, width, height); gl.uniform4f(at.from, ...from); gl.uniform4f(at.to, ...to); gl.uniform2f(at.focus, ...focus);
    gl.uniform1f(at.move, still ? (move >= 1 ? 1 : 0) : move); gl.uniform1f(at.lift, lift); gl.uniform1f(at.zoom, zoom); gl.uniform1f(at.change, change); gl.uniform1f(at.down, down ? 1 : 0);
    gl.uniform2f(at.grid, still ? 1 : COLS, still ? 1 : ROWS);
    attribute(2, 3, 12, still ? 0 : 12, 1);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, still ? 6 : 36, still ? 1 : COLS*ROWS);
  }};
};
