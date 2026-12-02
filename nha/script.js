document.addEventListener('DOMContentLoaded', () => {

const canvas = document.getElementById("shader");

const gl = canvas.getContext("webgl", {
    antialias: true,
    alpha: false
});

if (!gl) {
    throw new Error("WebGL não está disponível.");
}

const vertexSource = `
attribute vec2 a_position;

void main() {
    gl_Position = vec4(a_position, 0.0, 1.0);
}
`;

const fragmentSource = `
precision highp float;

uniform vec2 u_resolution;
uniform float u_time;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5);
}

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.0-2.0*f);

    return mix(
        mix(hash(i), hash(i+vec2(1.0,0.0)), f.x),
        mix(hash(i+vec2(0.0,1.0)), hash(i+vec2(1.0,1.0)), f.x),
        f.y
    );
}

float wave(vec2 p) {
    float v = 0.0, a = 0.5;

    for (int i = 0; i < 5; i++) {
        v += a * noise(p);
        p = p * 2.1 + vec2(1.3, 0.7);
        a *= 0.5;
    }

    return v;
}

void main() {
    vec2 uv = gl_FragCoord.xy / u_resolution.xy;
    uv.x *= u_resolution.x / u_resolution.y;

    float t = u_time * 0.4;

    float h = wave(uv * 3.0 + vec2(t * 0.3, 0.0)) +
              wave(uv * 5.0 + vec2(-t * 0.2, t * 0.1)) * 0.5;

    float eps = 0.01;

    float hx = wave((uv + vec2(eps, 0.0)) * 3.0 + vec2(t*0.3,0.0));
    float hy = wave((uv + vec2(0.0, eps)) * 3.0 + vec2(t*0.3,0.0));

    vec3 n = normalize(
        vec3(h - hx, h - hy, 0.015) *
        vec3(-1.0, -1.0, 1.0)
    );

    vec3 sun = normalize(vec3(0.5, 0.8, 1.0));

    float diff = max(dot(n, sun), 0.0);

    float spec = pow(
        max(dot(reflect(-sun, n), vec3(0.0, 0.0, 1.0)), 0.0),
        55.0
    );

    // Gradientes de preto e vermelho
    vec3 deep = vec3(0.002, 0.001, 0.001);
    vec3 darkRed = vec3(0.045, 0.0, 0.002);
    vec3 mediumRed = vec3(0.20, 0.0, 0.005);
    vec3 brightRed = vec3(0.65, 0.005, 0.015);

    // Variação orgânica da superfície
    float gradient = clamp(h * 0.85 + diff * 0.12, 0.0, 1.0);

    vec3 col = mix(
        deep,
        darkRed,
        smoothstep(0.20, 0.52, gradient)
    );

    col = mix(
        col,
        mediumRed,
        smoothstep(0.48, 0.76, gradient)
    );

    col = mix(
        col,
        brightRed,
        smoothstep(0.76, 0.95, gradient)
    );

    // Iluminação da superfície
    col *= 0.65 + diff * 0.65;

    // Reflexos vermelhos
    col += vec3(0.8, 0.005, 0.01) * spec * 1.8;
    col += vec3(0.5, 0.0, 0.005) * pow(spec, 4.0) * 0.5;

    // Gradiente escuro na parte superior
    col = mix(
        col,
        vec3(0.006, 0.0, 0.001),
        smoothstep(0.55, 1.0, uv.y) * 0.65
    );

    gl_FragColor = vec4(col, 1.0);
}
`;

function compileShader(type, source) {
    const shader = gl.createShader(type);

    gl.shaderSource(shader, source);
    gl.compileShader(shader);

    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        console.error(gl.getShaderInfoLog(shader));
        gl.deleteShader(shader);
        return null;
    }

    return shader;
}

const vertexShader = compileShader(gl.VERTEX_SHADER, vertexSource);
const fragmentShader = compileShader(gl.FRAGMENT_SHADER, fragmentSource);

if (!vertexShader || !fragmentShader) {
    throw new Error("Erro na compilação.");
}

const program = gl.createProgram();

gl.attachShader(program, vertexShader);
gl.attachShader(program, fragmentShader);
gl.linkProgram(program);

if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    console.error(gl.getProgramInfoLog(program));
    throw new Error("Erro ao vincular programa.");
}

gl.useProgram(program);

// GEOMETRIA
const vertices = new Float32Array([
    -1, -1,
     1, -1,
    -1,  1,
     1,  1
]);

const buffer = gl.createBuffer();

gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);

const position = gl.getAttribLocation(program, "a_position");

gl.enableVertexAttribArray(position);

gl.vertexAttribPointer(
    position,
    2,
    gl.FLOAT,
    false,
    0,
    0
);

const resolutionLocation = gl.getUniformLocation(program, "u_resolution");
const timeLocation = gl.getUniformLocation(program, "u_time");

function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    canvas.width = Math.floor(window.innerWidth * dpr);
    canvas.height = Math.floor(window.innerHeight * dpr);

    gl.viewport(0, 0, canvas.width, canvas.height);

    gl.uniform2f(
        resolutionLocation,
        canvas.width,
        canvas.height
    );
}

window.addEventListener("resize", resize);
resize();

function render(time) {
    gl.uniform1f(timeLocation, time * 0.001);

    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

    requestAnimationFrame(render);
}

requestAnimationFrame(render);

window.addEventListener("DOMContentLoaded",() => {
	const standBy = new IconButton("#stand-by");
});

class IconButton {
	animClass = "icon-btn--animated";

	constructor(el) {
		this.el = document.querySelector(el);

		this.init();
	}
	init() {
		const events = ["focus", "mouseover", "touchstart"];
		events.forEach(ev => {
			this.el?.addEventListener(ev,this.iconAnimPlay.bind(this));
		});

		const animEndEl = this.el?.querySelector("[data-anim-end]");
		animEndEl?.addEventListener("animationend",this.iconAnimStop.bind(this));
	}
	iconAnimPlay() {
		this.el?.classList.add(this.animClass);
	}
	iconAnimStop() {
		this.el?.classList.remove(this.animClass);
	}
}









})