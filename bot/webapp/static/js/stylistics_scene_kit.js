// Shared drawing helpers for the B1 and B2 scenes.
// Keep scenes light for phones: no SVG filters, only a few endless tweens per scene.
window.STYLISTICS_SCENES = {};
window.SceneKit = (() => {
const $$ = selector => [...document.querySelectorAll(`#scene ${selector}`)];
const rnd = gsap.utils.random;
const many = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('');
const svg = body => `<svg viewBox="0 0 360 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${body}</svg>`;
// Gradient from top to bottom; `across` turns it left to right.
const lin = (id, colors, across) => `<linearGradient id="${id}" x2="${across ? 1 : 0}" y2="${across ? 0 : 1}">${colors.map((c, i) => `<stop offset="${i / (colors.length - 1)}" stop-color="${c}"/>`).join('')}</linearGradient>`;
const sky = (id, ...colors) => `<defs>${lin(id, colors)}</defs><rect width="360" height="260" fill="url(#${id})"/>`;
const floor = (y, color, edge) => `<path d="M0 ${y}h360v${260 - y}H0z" fill="${color}"/><path d="M0 ${y}h360v5H0z" fill="${edge}"/>`;
const shadow = (x, y, rx) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${rx / 7}" fill="#000" opacity=".25"/>`;
const stars = (n, h = 130) => many(n, i => `<circle cx="${(i * 67 + 23) % 360}" cy="${(i * 41 + 11) % h}" r="${.8 + i % 3 * .5}" fill="#fff" opacity="${.4 + i % 3 * .25}"/>`);
const cloud = (x, y, s = 1, fill = '#fff', cls = 'cloud') => `<g transform="translate(${x} ${y}) scale(${s})"><g class="${cls}" fill="${fill}"><circle cx="-22" r="15"/><circle cy="-9" r="21"/><circle cx="24" cy="-1" r="16"/><rect x="-37" y="-1" width="77" height="17" rx="8.5"/></g></g>`;
const pine = (x, y, s = 1, fill = '#1f5c4d') => `<path transform="translate(${x} ${y}) scale(${s})" d="M-4 0v-8h-16l12-16h-8l10-15h-7L0-58l13 19H6l10 15H8l12 16H4v8z" fill="${fill}"/>`;
const tree = (x, y, s = 1, fill = '#3fa65a') => `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-4 0h8l-1-34h-6z" fill="#7a4a2b"/><circle cx="-12" cy="-40" r="15" fill="${fill}"/><circle cx="12" cy="-40" r="15" fill="${fill}"/><circle cy="-53" r="18" fill="${fill}"/></g>`;

// A mouth is always the same path, so GSAP can morph it: 6 smiles, -6 is sad.
const curve = c => `M-6 ${(-c / 2).toFixed(1)}q6 ${(c * 1.3).toFixed(1)} 12 0`;
const mouth = c => ({ attr: { d: curve(c) } });
const face = (x, y, s = 1, color = '#2a1712', c = 4, gap = 8) => `<g transform="translate(${x} ${y}) scale(${s})"><g class="eyes"><circle cx="${-gap}" r="2.6" fill="${color}"/><circle cx="${gap}" r="2.6" fill="${color}"/></g><g transform="translate(0 9)"><path class="mouth" d="${curve(c)}" stroke="${color}" stroke-width="2.4" fill="none" stroke-linecap="round"/></g></g>`;
const bigEyes = (x, y, s = 1, gap = 9) => `<g transform="translate(${x} ${y}) scale(${s})"><g class="eyes"><circle cx="${-gap}" r="7.5" fill="#fff"/><circle cx="${gap}" r="7.5" fill="#fff"/><circle class="pup" cx="${1 - gap}" r="3.6" fill="#1b1420"/><circle class="pup" cx="${gap + 1}" r="3.6" fill="#1b1420"/></g></g>`;

const HAIR = {
  short: c => `<path d="M-18-14q-2-21 18-21 20 0 18 21-5-9-12-11-12 4-24 11z" fill="${c}"/>`,
  long: c => `<path d="M-19 6q-5-42 19-42T19 6l-6-1q3-14-1-25-12 3-24 0-4 11-1 25z" fill="${c}"/>`,
  bun: c => `<circle cy="-38" r="9" fill="${c}"/><path d="M-18-13q-1-21 18-21t18 21q-6-10-18-10t-18 10z" fill="${c}"/>`,
  curly: c => [[-15, -19], [-9, -30], [3, -34], [13, -27], [17, -16]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="8.5" fill="${c}"/>`).join(''),
  none: () => ''
};
// A standing figure, feet at (x, y), about 115 units tall. Arms hang down; o.a turns them.
// Animate #id, "#id .head", "#id .mouth", "#id .armL", "#id .armR", "#id .leg".
const arm = (cls, x, turn, color, skin, hold = '') => `<g transform="translate(${x} -71) rotate(${turn})"><g class="${cls}"><path d="M0 2v25" stroke="${color}" stroke-width="11" stroke-linecap="round"/><circle cy="34" r="6" fill="${skin}"/>${hold}</g></g>`;
const person = (id, x, y, o = {}) => {
  const { skin = '#f5c19b', hair = '#43231a', style = 'short', shirt = '#10b981', pants = '#26365f', a = [12, -12], s = 1, flip = 1, hold = '', holdL = '', hat = '', c = 4, body = '', legs = true } = o;
  return `<g transform="translate(${x} ${y}) scale(${s * flip} ${s})">${legs ? '<ellipse rx="28" ry="4" fill="#000" opacity=".25"/>' : ''}<g id="${id}">
    ${legs ? [-8, 8].map(k => `<g transform="translate(${k} -38)"><g class="leg"><path d="M0 0v32" stroke="${pants}" stroke-width="11" stroke-linecap="round"/><path d="M-5 38q0-7 6-7t8 7z" fill="#1b1a22"/></g></g>`).join('') : ''}
    ${arm('armL', -16, a[0], shirt, skin, holdL)}<path d="M-19-34q-3-28-1-40 4-8 20-8t20 8q2 12-1 40z" fill="${shirt}"/>${body}
    <g transform="translate(0 -80)"><g class="head"><path d="M-5-4h10v9H-5z" fill="${skin}"/><circle cy="-14" r="18" fill="${skin}"/>${HAIR[style](hair)}${face(2, -13, .95, '#2a1712', c, 6.5)}${hat}</g></g>
    ${arm('armR', 16, a[1], shirt, skin, hold)}</g></g>`;
};

// Turn a group around its own zero point (arms, heads, wheels).
const turn = (rotation, o = {}) => ({ rotation, svgOrigin: '0 0', ...o });
const loop = (target, vars) => gsap.to(target, { repeat: -1, yoyo: true, ease: 'sine.inOut', ...vars });
const blink = (target, wait = 2.4) => gsap.to(target, { keyframes: { scaleY: [1, .1, 1] }, transformOrigin: '50% 50%', duration: .18, delay: wait / 2, repeat: -1, repeatDelay: wait });
const shake = (tl, target, o = {}, at) => tl.to(target, { x: 5, duration: .05, repeat: 9, yoyo: true, ...o }, at).to(target, { x: 0, duration: .05 });

// Confetti: fx() draws hidden pieces, burst() throws them out.
const COLORS = ['#facc15', '#34d399', '#38bdf8', '#fb7185', '#fff'];
const fx = (x, y, n = 18, colors = COLORS) => `<g transform="translate(${x} ${y})">${many(n, i => i % 2 ? `<circle class="fx" r="${2.5 + i % 3}" fill="${colors[i % colors.length]}" opacity="0"/>` : `<rect class="fx" x="-3" y="-4" width="6" height="8" rx="1" fill="${colors[i % colors.length]}" opacity="0"/>`)}</g>`;
const burst = (tl, at, far = 90) => tl.fromTo('.fx', { x: 0, y: 0, opacity: 1, rotation: 0 }, { x: i => Math.cos(i * 2.4) * far * (.5 + i % 4 * .2), y: i => Math.sin(i * 2.4) * far * .7 - 18, rotation: 200, duration: .55, ease: 'power3.out' }, at).to('.fx', { y: '+=46', opacity: 0, duration: .45, ease: 'power1.in' });

return { $$, rnd, many, svg, lin, sky, floor, shadow, stars, cloud, pine, tree, curve, mouth, face, bigEyes, person, turn, loop, blink, shake, fx, burst };
})();
