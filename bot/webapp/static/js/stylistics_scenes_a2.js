// A2 scenes for the Stylistics Mini App.
// Each scene: art (SVG markup), idle() loop, win() and fail() GSAP timelines.
// fail() must return the scene to its idle look because the user tries again.
(() => {
const $$ = selector => [...document.querySelectorAll(`#scene ${selector}`)];
const rnd = gsap.utils.random;
const many = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('');
const svg = body => `<svg viewBox="0 0 360 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${body}</svg>`;

// Hot coffee by a snowy window
const cafe = {
  art: svg(`<defs>
    <linearGradient id="c1" x2="0" y2="1"><stop stop-color="#5b2c1d"/><stop offset="1" stop-color="#2a130f"/></linearGradient>
    <linearGradient id="c2" x2="0" y2="1"><stop stop-color="#16295c"/><stop offset="1" stop-color="#5b5fa8"/></linearGradient>
    <linearGradient id="c3" x2="1"><stop stop-color="#ffb14a"/><stop offset=".55" stop-color="#f97316"/><stop offset="1" stop-color="#b93a0c"/></linearGradient>
    <linearGradient id="c4" x2="0" y2="1"><stop stop-color="#a8623a"/><stop offset="1" stop-color="#5a2c1b"/></linearGradient>
    <radialGradient id="c5"><stop stop-color="#ffb347" stop-opacity=".75"/><stop offset="1" stop-color="#ffb347" stop-opacity="0"/></radialGradient>
    <clipPath id="cw"><rect x="38" y="16" width="284" height="138" rx="10"/></clipPath></defs>
    <rect width="360" height="260" fill="url(#c1)"/>
    <g clip-path="url(#cw)"><rect x="38" y="16" width="284" height="138" fill="url(#c2)"/><circle cx="272" cy="48" r="17" fill="#fff3c9"/>
      <path d="M38 124l40-34 34 28 46-44 52 46 36-30 76 48v20H38z" fill="#2b3a75"/><path d="M38 138q70-22 140-6t144-8v32H38z" fill="#dfe8ff"/>
      ${many(5, i => `<g transform="translate(${62 + i * 58} ${112 + i % 2 * 8})"><path d="M0 24L11-4 22 24z" fill="#173d45"/><path d="M4 12L11-4 18 12z" fill="#e8f1ff"/></g>`)}
      ${many(34, i => `<circle class="snow" cx="${40 + i * 8.4}" cy="10" r="${1 + i % 3 * .7}" fill="#fff"/>`)}</g>
    <rect x="38" y="16" width="284" height="138" rx="10" fill="none" stroke="#8a4b2d" stroke-width="9"/><path d="M180 16v138" stroke="#8a4b2d" stroke-width="6"/>
    <circle class="warm" cx="180" cy="168" r="120" fill="url(#c5)"/>
    <path d="M0 196h360v64H0z" fill="url(#c4)"/><path d="M0 196h360v5H0z" fill="#d08a57"/>
    <g opacity=".6">${many(5, i => `<path class="steam" d="M${146 + i * 17} 124q-14-18 0-34t0-34" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0"/>`)}</g>
    <ellipse cx="180" cy="221" rx="88" ry="14" fill="#2b1109" opacity=".5"/><ellipse cx="180" cy="214" rx="80" ry="13" fill="#fff0dc"/><ellipse cx="180" cy="211" rx="62" ry="8" fill="#e3c7a6"/>
    <g id="mug"><path d="M228 142c44-8 46 46-8 46" fill="none" stroke="#cf4c12" stroke-width="13" stroke-linecap="round"/>
      <path d="M126 126h108c0 50-10 86-32 86h-44c-22 0-32-36-32-86z" fill="url(#c3)"/><path d="M139 140c1 28 6 48 14 58" stroke="#ffe0ae" stroke-width="6" stroke-linecap="round" fill="none" opacity=".75"/>
      <ellipse cx="180" cy="126" rx="54" ry="12" fill="#ffd9a3"/><ellipse id="coffee" cx="180" cy="128" rx="47" ry="8.5" fill="#3b1608"/>
      <g id="face"><circle cx="165" cy="163" r="4.5" fill="#3b1608"/><circle cx="197" cy="163" r="4.5" fill="#3b1608"/><path id="mouth" d="M174 173q7 7 14 0" stroke="#3b1608" stroke-width="3.5" fill="none" stroke-linecap="round"/><circle cx="156" cy="173" r="6" fill="#ff6a3d" opacity=".7"/><circle cx="206" cy="173" r="6" fill="#ff6a3d" opacity=".7"/></g></g>
    <rect class="frost" width="360" height="260" fill="#5aa7ff" opacity="0"/>`),
  idle() {
    $$('.snow').forEach(e => gsap.fromTo(e, { y: 0, x: 0 }, { y: 150, x: rnd(-22, 22), duration: rnd(3, 7), repeat: -1, delay: -rnd(0, 7), ease: 'none' }));
    $$('.steam').forEach((e, i) => gsap.timeline({ repeat: -1, delay: i * .45 }).fromTo(e, { y: 18, opacity: 0, scaleX: .7 }, { y: -4, opacity: .5, duration: 1, ease: 'sine.out' }).to(e, { y: -34, opacity: 0, scaleX: 1.7, duration: 1.3, ease: 'sine.in' }));
    gsap.to('#coffee', { scaleX: .95, transformOrigin: '50% 50%', duration: 1.1, yoyo: true, repeat: -1, ease: 'sine.inOut' });
  },
  win: () => gsap.timeline()
    .to('#mug', { scaleY: .86, scaleX: 1.08, transformOrigin: '50% 100%', duration: .18 })
    .to('#mug', { scaleY: 1.1, scaleX: .95, y: -26, duration: .28, ease: 'power2.out' })
    .to('.steam', { strokeWidth: 20, duration: .3 }, '<').to('.warm', { scale: 1.9, transformOrigin: '50% 50%', duration: .5 }, '<')
    .to('#mouth', { attr: { d: 'M172 171q9 16 18 0' }, duration: .2 }, '<')
    .to('#mug', { y: 0, scaleX: 1, scaleY: 1, duration: .7, ease: 'bounce.out' }),
  fail: () => gsap.timeline().to('.frost', { opacity: .45, duration: .2 }).to('#mug', { x: 5, duration: .045, repeat: 13, yoyo: true }, '<')
    .to('#mouth', { attr: { d: 'M174 178q7-8 14 0' }, duration: .1 }, '<').to('.frost', { opacity: 0, duration: .6 }).set('#mug', { x: 0 }).to('#mouth', { attr: { d: 'M174 173q7 7 14 0' } })
};

// Departing train
const train = {
  art: svg(`<defs>
    <linearGradient id="t1" x2="0" y2="1"><stop stop-color="#3b1d6e"/><stop offset=".5" stop-color="#d9487d"/><stop offset="1" stop-color="#ffb35c"/></linearGradient>
    <linearGradient id="t2" x2="0" y2="1"><stop stop-color="#fff"/><stop offset=".6" stop-color="#e8ecf7"/><stop offset="1" stop-color="#aab3cf"/></linearGradient>
    <linearGradient id="t3" x2="0" y2="1"><stop stop-color="#4a4370"/><stop offset="1" stop-color="#221d3d"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#t1)"/><circle id="sun" cx="248" cy="104" r="34" fill="#ffe29a"/>
    <path d="M0 132l58-50 46 36 60-62 70 70 44-32 82 46v60H0z" fill="#7a2f74"/><path d="M0 154q60-34 130-10t130-6 100 4v40H0z" fill="#4d2160"/>
    <g id="trees">${many(9, i => `<path d="M${i * 46 + 6} 176l12-34 12 34z" fill="#31164a"/>`)}</g>
    <path d="M0 186h360v10H0z" fill="#241c3a"/><g id="lines">${many(9, i => `<path d="M-160 ${96 + i * 10}h${70 + i % 3 * 40}" stroke="#fff" stroke-width="${1.5 + i % 2}" stroke-linecap="round" opacity="0"/>`)}</g>
    <g id="train"><path d="M-240 100h430c44 0 78 34 96 66 4 8-2 16-12 16h-514z" fill="url(#t2)"/><path d="M-240 158h522c8 12 2 24-8 24h-514z" fill="#e11d48"/>
      <path d="M212 112c24 6 42 22 54 38h-62v-38z" fill="#1b2547"/><path d="M220 118c14 5 24 12 33 23" stroke="#8fb5ff" stroke-width="3" fill="none" opacity=".7"/>
      ${many(6, i => `<rect x="${-190 + i * 62}" y="112" width="48" height="30" rx="7" fill="#ffd873"/><circle cx="${-166 + i * 62}" cy="131" r="7" fill="#7b3b58"/><path d="M${-178 + i * 62} 142q12-14 24 0z" fill="#7b3b58"/>`)}
      <circle class="lamp" cx="276" cy="168" r="5" fill="#fff6c9"/><path class="lamp" d="M278 168l110-22v48z" fill="#fff3b0" opacity=".28"/></g>
    <path d="M0 196h360v64H0z" fill="url(#t3)"/><path d="M0 196h360v6H0z" fill="#facc15"/>
    <g id="clock"><path d="M288 72v128" stroke="#1d1733" stroke-width="7"/><circle cx="288" cy="56" r="25" fill="#fff" stroke="#1d1733" stroke-width="6"/><path id="hh" d="M288 56v-11" stroke="#1d1733" stroke-width="4" stroke-linecap="round"/><path id="mh" d="M288 56v-17" stroke="#e11d48" stroke-width="3" stroke-linecap="round"/></g>
    <g id="man"><ellipse cx="100" cy="246" rx="34" ry="5" fill="#120e22" opacity=".6"/>
      <path class="leg" d="M96 212l-4 32" stroke="#1d2a4d" stroke-width="10" stroke-linecap="round"/><path class="leg" d="M106 212l4 32" stroke="#26365f" stroke-width="10" stroke-linecap="round"/>
      <path d="M84 178q17-13 34 0l3 38H81z" fill="#10b981"/><path id="arm" d="M112 182l20 18" stroke="#0c9469" stroke-width="9" stroke-linecap="round"/><path d="M88 182l-9 26" stroke="#0c9469" stroke-width="9" stroke-linecap="round"/>
      <circle cx="102" cy="156" r="16" fill="#f5c19b"/><path d="M86 154q0-20 18-19 15 1 14 15-14-7-32 4z" fill="#43231a"/><circle cx="111" cy="157" r="2" fill="#2a1712"/><path id="scarf" d="M90 171q12 7 24 0l-2 8q-10 4-20 0l-22 8 4-9z" fill="#facc15"/></g>
    <g id="case"><path d="M53 208v-10h14v10" fill="none" stroke="#e7b27a" stroke-width="4"/><rect x="40" y="207" width="40" height="36" rx="6" fill="#c2702d"/><path d="M50 207v36M70 207v36" stroke="#8c4a18" stroke-width="4"/></g>`),
  idle() {
    gsap.to('#train', { y: 1.5, duration: .12, repeat: -1, yoyo: true });
    gsap.to('.lamp', { opacity: '-=.12', duration: .8, repeat: -1, yoyo: true });
    gsap.to('#mh', { rotation: 360, svgOrigin: '288 56', duration: 9, repeat: -1, ease: 'none' });
    gsap.to('#scarf', { skewY: 5, duration: .7, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#man', { scaleY: .985, transformOrigin: '50% 100%', duration: 1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win: () => gsap.timeline()
    .to('#train', { x: -10, duration: .25, ease: 'power1.out' }).to('#train', { x: 680, duration: 1.25, ease: 'power3.in' })
    .fromTo('#lines path', { x: 0, opacity: .8 }, { x: 760, opacity: 0, duration: .5, stagger: .05, ease: 'none' }, '-=.6')
    .to('#man', { x: 92, duration: 1, ease: 'power1.in' }, .45).to('.leg', { rotation: i => i ? -32 : 32, transformOrigin: '50% 0%', duration: .13, repeat: 7, yoyo: true }, '<')
    .to('#arm', { rotation: -85, svgOrigin: '112 182', duration: .25 }, '<').to('#scarf', { scaleX: 1.7, transformOrigin: '100% 50%', duration: .3 }, '<')
    .to('#case', { rotation: 90, svgOrigin: '80 243', duration: .6, ease: 'bounce.out' }, '<.1')
    .to('.leg', { rotation: 0, duration: .15 }, 1.6).to('#arm', { rotation: 0, duration: .5, ease: 'bounce.out' }, 1.7),
  fail: () => gsap.timeline().to('#clock', { rotation: 7, svgOrigin: '288 200', duration: .07, repeat: 9, yoyo: true }).to('#man', { x: -7, duration: .12, repeat: 3, yoyo: true }, '<').to('.lamp', { fill: '#ff3b30', duration: .12, repeat: 3, yoyo: true }, '<')
};

// Cat in the rain and an umbrella
const rain = {
  art: svg(`<defs>
    <linearGradient id="r1" x2="0" y2="1"><stop stop-color="#0a1433"/><stop offset="1" stop-color="#245a86"/></linearGradient>
    <linearGradient id="r2" x2="0" y2="1"><stop stop-color="#7187a8"/><stop offset="1" stop-color="#34456a"/></linearGradient>
    <linearGradient id="r3" x2="0" y2="1"><stop stop-color="#1d3a5c"/><stop offset="1" stop-color="#0c1a30"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#r1)"/>
    ${many(8, i => { const h = [70, 104, 58, 92, 120, 64, 98, 76][i]; return `<rect x="${i * 46 - 4}" y="${200 - h}" width="42" height="${h}" fill="#10244a"/>` + many(6, j => (i + j) % 3 ? `<rect x="${i * 46 + 4 + j % 2 * 16}" y="${210 - h + (j >> 1) * 18}" width="8" height="9" rx="1.5" fill="#ffd36a" opacity="${.35 + j % 3 * .25}"/>` : ''); })}
    <path id="bolt" d="M262 50l-22 42h16l-12 36 38-50h-17l14-28z" fill="#fff3a6" opacity="0"/>
    <g id="clouds">${[[70, 34], [190, 24], [300, 38]].map(([x, y]) => `<g class="cloud" fill="url(#r2)"><circle cx="${x - 34}" cy="${y + 8}" r="24"/><circle cx="${x}" cy="${y - 4}" r="33"/><circle cx="${x + 36}" cy="${y + 6}" r="26"/><rect x="${x - 56}" y="${y + 4}" width="116" height="28" rx="14"/></g>`).join('')}</g>
    <path d="M0 200h360v60H0z" fill="url(#r3)"/>
    ${[[70, 232], [282, 240], [190, 246]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="46" ry="7" fill="#4f8fc0" opacity=".45"/><ellipse class="rip" cx="${x}" cy="${y}" rx="30" ry="5" fill="none" stroke="#bfe3ff" stroke-width="1.5"/>`).join('')}
    <g id="umb" opacity="0"><path d="M180 60v112q0 14 13 14" stroke="#e8edf6" stroke-width="5" fill="none" stroke-linecap="round"/>
      <g id="canopy"><path d="M76 124a104 72 0 0 1 208 0q-17-14-35 0-17-14-35 0-17-14-34 0-17-14-34 0-18-14-35 0-18-14-35 0z" fill="#10b981"/><path d="M146 124q2-56 34-72 32 16 34 72-17-14-34 0-17-14-34 0z" fill="#facc15"/><path d="M111 124q10-58 69-72-32 16-34 72-17-14-35 0z" fill="#34d399"/><path d="M180 52v-9" stroke="#e8edf6" stroke-width="5" stroke-linecap="round"/></g></g>
    <g id="cat"><ellipse cx="180" cy="234" rx="44" ry="6" fill="#050d1c" opacity=".6"/><path id="tail" d="M208 224c34 4 30-30 18-34" stroke="#f08a33" stroke-width="10" fill="none" stroke-linecap="round"/>
      <path d="M150 232c-4-42 12-58 30-58s34 16 30 58z" fill="#f59a42"/><path d="M166 232c0-26 6-34 14-34s14 8 14 34z" fill="#ffe3c2"/>
      <g id="head"><path d="M152 168l-2-32 20 13zM208 168l2-32-20 13z" fill="#f08a33"/><path d="M156 156l-2-12 9 6zM204 156l2-12-9 6z" fill="#ffc0b0"/><ellipse cx="180" cy="168" rx="33" ry="27" fill="#f59a42"/><path d="M180 142v11M170 144l2 8M190 144l-2 8" stroke="#c9631a" stroke-width="3.5" stroke-linecap="round"/>
        <g class="eye"><ellipse cx="168" cy="166" rx="6" ry="7" fill="#10241d"/><circle cx="170" cy="163" r="2.2" fill="#fff"/></g><g class="eye"><ellipse cx="192" cy="166" rx="6" ry="7" fill="#10241d"/><circle cx="194" cy="163" r="2.2" fill="#fff"/></g>
        <path d="M176 175h8l-4 4z" fill="#e0567a"/><path id="catm" d="M172 185q8-6 16 0" stroke="#7a3410" stroke-width="2.5" fill="none" stroke-linecap="round"/><path d="M152 174l-14-3M152 179l-13 4M208 174l14-3M208 179l13 4" stroke="#ffe3c2" stroke-width="1.8" stroke-linecap="round"/></g></g>
    <g id="drops">${many(60, i => `<path class="drop" d="M${(i * 37) % 372} 48l-4 17" stroke="#b9e0ff" stroke-width="2" stroke-linecap="round" opacity=".7"/>`)}</g>
    <g id="splash">${many(22, i => `<circle cx="${84 + i * 9}" cy="${118 - Math.sin(i / 21 * Math.PI) * 62}" r="2.6" fill="#d9f0ff" opacity="0"/>`)}</g>
    <rect id="flash" width="360" height="260" fill="#eaf4ff" opacity="0"/>`),
  idle() {
    $$('.drop').forEach(e => gsap.fromTo(e, { y: 0, x: 0 }, { y: 200, x: -34, duration: rnd(.5, .85), repeat: -1, delay: -rnd(0, 1), ease: 'none' }));
    $$('.cloud').forEach(e => gsap.to(e, { x: rnd(-16, 16), duration: rnd(2.5, 4), yoyo: true, repeat: -1, ease: 'sine.inOut' }));
    gsap.fromTo('.rip', { scale: .2, opacity: 1, transformOrigin: '50% 50%' }, { scale: 1.6, opacity: 0, duration: 1.1, stagger: { each: .35, repeat: -1 } });
    gsap.to('#tail', { rotation: 14, svgOrigin: '208 224', duration: .8, yoyo: true, repeat: -1, ease: 'sine.inOut' });
    gsap.to('.eye', { keyframes: { scaleY: [1, .1, 1] }, transformOrigin: '50% 50%', duration: .18, repeat: -1, repeatDelay: 1.6 });
    gsap.to('#cat', { x: 1.2, duration: .07, yoyo: true, repeat: -1 });
  },
  win: () => gsap.timeline()
    .set('#canopy', { scaleX: .08, scaleY: 1.25, svgOrigin: '180 52' }).fromTo('#umb', { y: -190, opacity: 1 }, { y: 0, duration: .5, ease: 'power3.in' })
    .to('#cat', { scaleY: .85, transformOrigin: '50% 100%', duration: .1 })
    .to('#canopy', { scaleX: 1, scaleY: 1, duration: 1, ease: 'elastic.out(1,.4)' }).to('#cat', { scaleY: 1, duration: .6, ease: 'elastic.out(1,.4)' }, '<')
    .to('#splash circle', { opacity: 1, duration: .05 }, '<').to('#splash circle', { x: i => (i - 10.5) * 9, y: () => rnd(-50, -10), duration: .35, ease: 'power2.out' }, '<').to('#splash circle', { y: 80, opacity: 0, duration: .45, ease: 'power2.in' })
    .to('#catm', { attr: { d: 'M170 182q10 11 20 0' }, duration: .2 }, .9).to('#head', { rotation: 8, svgOrigin: '180 190', duration: .25, repeat: 3, yoyo: true }, 1),
  fail: () => gsap.timeline().to('#flash', { opacity: .85, duration: .05, repeat: 3, yoyo: true }).to('#bolt', { opacity: 1, duration: .05 }, '<').to('#cat', { y: -34, duration: .2, yoyo: true, repeat: 1, ease: 'power2.out' }, '<').to('#bolt', { opacity: 0, duration: .4 })
};

// Phone running out of battery
const phone = {
  art: svg(`<defs><linearGradient id="p1" x2="1" y2="1"><stop stop-color="#1b1140"/><stop offset="1" stop-color="#0d5c63"/></linearGradient>
    <linearGradient id="p2" x2="1" y2="1"><stop stop-color="#5b6cff"/><stop offset="1" stop-color="#2a2f86"/></linearGradient>${['#ff7ab8', '#ffb35c', '#38bdf8', '#a78bfa'].map((c, i) => `<radialGradient id="pb${i}"><stop offset=".45" stop-color="${c}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`).join('')}</defs>
    <rect width="360" height="260" fill="url(#p1)"/><g>${[[50, 60, 36], [310, 50, 43], [60, 190, 41], [306, 180, 34]].map(([x, y, r], i) => `<circle class="bokeh" cx="${x}" cy="${y}" r="${r}" fill="url(#pb${i})" opacity=".5"/>`).join('')}</g>
    <circle id="aura" cx="180" cy="102" r="92" fill="#10b981" opacity="0"/>
    <g id="plug"><path d="M180 214c0 30-40 20-40 60" stroke="#f4f6ff" stroke-width="7" fill="none"/><rect x="164" y="190" width="32" height="30" rx="8" fill="#f4f6ff"/><rect x="171" y="178" width="18" height="14" rx="3" fill="#9aa4c7"/></g>
    <g id="cell"><path d="M130 108q-24 6-28 30M230 108q24 6 28 30" stroke="#8b93c9" stroke-width="8" fill="none" stroke-linecap="round"/><rect x="128" y="22" width="104" height="156" rx="20" fill="#0c0f22" stroke="#8b93c9" stroke-width="4"/><rect id="display" x="136" y="30" width="88" height="140" rx="13" fill="url(#p2)"/><rect x="166" y="34" width="28" height="7" rx="3.5" fill="#0c0f22"/>
      <rect x="152" y="54" width="52" height="26" rx="7" fill="#0c0f22" stroke="#fff" stroke-width="3"/><rect x="206" y="62" width="5" height="10" rx="2" fill="#fff"/><rect id="charge" x="156" y="58" width="7" height="18" rx="3" fill="#ff3b30"/>
      <ellipse class="peye" cx="164" cy="112" rx="6" ry="7" fill="#fff"/><ellipse class="peye" cx="196" cy="112" rx="6" ry="7" fill="#fff"/><path id="pmouth" d="M170 138q10-9 20 0" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/><path id="sweat" d="M212 92q8 11 0 15-8-4 0-15z" fill="#8fe0ff"/></g>
    ${[[92, 60], [268, 70], [84, 140], [276, 146]].map(([x, y]) => `<path class="zap" d="M${x + 5} ${y - 16}l-14 19h9l-5 15 16-21h-9z" fill="#facc15" opacity="0"/>`).join('')}<rect id="dark" width="360" height="260" fill="#04060f" opacity="0"/>`),
  idle() {
    gsap.set('#plug', { y: 62 });
    gsap.to('#charge', { opacity: .15, duration: .5, repeat: -1, yoyo: true });
    gsap.to('#cell', { rotation: 2.5, svgOrigin: '180 178', duration: 1.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.peye', { scaleY: .35, transformOrigin: '50% 100%', duration: 1.4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('#sweat', { y: 0, opacity: 1 }, { y: 26, opacity: 0, duration: 1.5, repeat: -1 });
    $$('.bokeh').forEach(e => gsap.to(e, { x: rnd(-18, 18), y: rnd(-14, 14), duration: rnd(2, 4), repeat: -1, yoyo: true, ease: 'sine.inOut' }));
  },
  win() {
    gsap.killTweensOf('#charge, .peye, #sweat, #cell');
    return gsap.timeline().set('#sweat', { opacity: 0 }).set('#charge', { opacity: 1 })
      .to('#plug', { y: 0, duration: .35, ease: 'back.in(1.4)' }).to('#cell', { rotation: 0, y: -14, duration: .12, yoyo: true, repeat: 1 })
      .to('.peye', { scaleY: 1.3, duration: .15 }, '<').to('#pmouth', { attr: { d: 'M167 132q13 18 26 0' }, duration: .2 }, '<')
      .to('#charge', { attr: { width: 44 }, fill: '#34d399', duration: .9, ease: 'steps(5)' }).to('#aura', { opacity: .35, duration: .6 }, '<')
      .fromTo('.zap', { opacity: 0, scale: .2, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1.25, duration: .35, stagger: .12, ease: 'back.out(3)' }, '<').to('.zap', { opacity: 0, y: -20, duration: .35 });
  },
  fail: () => gsap.timeline().to('#dark', { opacity: .88, duration: .07, repeat: 5, yoyo: true }).to('#cell', { y: 10, duration: .2, repeat: 1, yoyo: true }, '<').set('#dark', { opacity: 0 })
};

// Vase falling off a table
const vase = {
  art: svg(`<defs><linearGradient id="v1" x2="0" y2="1"><stop stop-color="#0f5f63"/><stop offset="1" stop-color="#0a3340"/></linearGradient><linearGradient id="v2" x2="1"><stop stop-color="#9ad7ff"/><stop offset=".5" stop-color="#3b82f6"/><stop offset="1" stop-color="#1e3a9c"/></linearGradient><linearGradient id="v3" x2="0" y2="1"><stop stop-color="#e0965a"/><stop offset="1" stop-color="#95522a"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#v1)"/>${many(8, i => `<path d="M${i * 48} 0v196" stroke="#fff" stroke-width="16" opacity=".025"/>`)}
    <rect x="216" y="28" width="90" height="66" rx="5" fill="#f3d9a5" stroke="#7a4424" stroke-width="6"/><circle cx="284" cy="48" r="9" fill="#f97316"/><path d="M219 91l26-34 20 22 14-13 24 25z" fill="#2f7d6b"/>
    <path d="M0 196h360v64H0z" fill="#5c3424"/><path d="M0 196h360v5H0z" fill="#8a5237"/><ellipse cx="262" cy="224" rx="66" ry="12" fill="#c2413b"/><ellipse cx="262" cy="224" rx="50" ry="8" fill="none" stroke="#f3d9a5" stroke-width="2"/>
    <path d="M44 138h13v90H44zM156 138h13v90h-13z" fill="#7a4424"/><path d="M20 126h172q6 0 6 7t-6 7H20z" fill="url(#v3)"/>
    <g id="kitty"><path d="M36 126c-4-34 8-46 24-46s28 12 24 46z" fill="#4b5563"/><path d="M42 62l-3-20 15 8zM76 62l4-20-16 8z" fill="#4b5563"/><circle cx="60" cy="66" r="22" fill="#5d6879"/><circle cx="53" cy="64" r="5" fill="#fde047"/><circle cx="69" cy="64" r="5" fill="#fde047"/><circle class="pup" cx="54" cy="64" r="2.5" fill="#111"/><circle class="pup" cx="70" cy="64" r="2.5" fill="#111"/><path d="M58 72h6l-3 3z" fill="#f9a8d4"/><path id="paw" d="M80 112q20 0 32 5" stroke="#5d6879" stroke-width="13" stroke-linecap="round" fill="none"/></g>
    <ellipse id="puddle" cx="262" cy="222" rx="50" ry="8" fill="#8fd3ff" opacity=".75"/>
    <g id="pot"><g id="flowers"><path d="M166 82q-4-22-16-30M168 82V40M170 82q4-20 18-26" stroke="#34d399" stroke-width="4" fill="none"/>${[[149, 48, '#f472b6'], [168, 34, '#facc15'], [190, 52, '#fb7185']].map(([x, y, c]) => many(5, i => `<circle cx="${x + 7 * Math.cos(i * 1.257)}" cy="${y + 7 * Math.sin(i * 1.257)}" r="5.5" fill="${c}"/>`) + `<circle cx="${x}" cy="${y}" r="5" fill="#fff7d6"/>`).join('')}</g>
      <path d="M154 80h28c-2 12 14 20 10 34-2 8-8 12-12 12h-24c-4 0-10-4-12-12-4-14 12-22 10-34z" fill="url(#v2)"/><path d="M148 104q20 9 40 0" stroke="#fff" stroke-width="3" fill="none"/><path d="M151 94q-4 10 0 18" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7" fill="none"/></g>
    <g id="shards">${many(14, i => `<path class="shard" d="M${256 + i % 4 * 4} 216l${8 + i % 3 * 4}-${9 + i % 4 * 3} ${4 + i % 2 * 5} ${13 + i % 3 * 2}z" fill="${['#9ad7ff', '#3b82f6', '#1e3a9c'][i % 3]}" opacity="0"/>`)}</g><path id="crash" d="M262 168l9 24 24-12-9 24 26 8-26 9 8 22-32-12-30 12 8-22-26-9 26-8-10-24 24 12z" fill="#facc15" opacity="0"/>`),
  idle() {
    gsap.set('#puddle', { scale: 0, transformOrigin: '50% 50%' });
    gsap.to('#paw', { x: 22, duration: .5, repeat: -1, yoyo: true, repeatDelay: .7, ease: 'power2.inOut' });
    gsap.to('#pot', { rotation: 5, svgOrigin: '182 126', duration: .25, repeat: -1, yoyo: true, repeatDelay: .95, delay: .25, ease: 'sine.inOut' });
    gsap.to('#flowers', { rotation: 4, svgOrigin: '168 82', duration: 1.3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.pup', { x: 2, duration: .4, repeat: -1, yoyo: true, repeatDelay: 1.2 });
  },
  win() {
    gsap.killTweensOf('#pot, #paw');
    return gsap.timeline().to('#paw', { x: 34, duration: .16, ease: 'power3.out' }).to('#pot', { rotation: 38, svgOrigin: '192 126', duration: .4, ease: 'power1.in' }, '<.06')
      .to('#pot', { rotation: 125, x: 72, y: 94, duration: .42, ease: 'power2.in' }).set('#pot', { opacity: 0 }).set('.shard', { opacity: 1 })
      .fromTo('#crash', { opacity: 1, scale: .2, transformOrigin: '50% 50%' }, { scale: 1.5, opacity: 0, duration: .45, ease: 'power2.out' })
      .to('.shard', { x: i => (i - 6.5) * 10, y: () => rnd(-76, -24), rotation: () => rnd(-240, 240), transformOrigin: '50% 50%', duration: .38, ease: 'power2.out' }, '<').to('#puddle', { scale: 1.15, duration: .8, ease: 'power2.out' }, '<')
      .to('.shard', { y: () => rnd(-2, 10), rotation: '+=120', duration: .5, ease: 'bounce.out' }, '<.38').to('#kitty', { y: -12, duration: .12, yoyo: true, repeat: 1 }, '<').to('#paw', { x: 0, duration: .3 }, '<');
  },
  fail: () => gsap.timeline().to('#flowers', { rotation: 16, svgOrigin: '168 82', duration: .1, repeat: 7, yoyo: true }).to('#kitty', { x: -8, duration: .1, repeat: 5, yoyo: true }, '<').set('#kitty', { x: 0 })
};

// Alarm clock at dawn
const alarm = {
  art: svg(`<defs><linearGradient id="a1" x2="0" y2="1"><stop stop-color="#141a4b"/><stop offset="1" stop-color="#3d3a8c"/></linearGradient><linearGradient id="a2" x2="0" y2="1"><stop stop-color="#62c6ff"/><stop offset="1" stop-color="#ffd9a0"/></linearGradient><linearGradient id="a3" x2="1" y2="1"><stop stop-color="#ff8fa3"/><stop offset="1" stop-color="#d61f4c"/></linearGradient><clipPath id="aw"><rect x="196" y="22" width="126" height="126" rx="12"/></clipPath></defs>
    <rect width="360" height="260" fill="#33245e"/>${many(24, i => `<circle cx="${i % 8 * 52 + (i >> 3) % 2 * 26}" cy="${24 + (i >> 3) * 62}" r="4" fill="#fff" opacity=".05"/>`)}
    <g clip-path="url(#aw)"><rect x="196" y="22" width="126" height="126" fill="url(#a1)"/>${many(12, i => `<circle class="star" cx="${204 + i * 29 % 114}" cy="${30 + i * 37 % 76}" r="1.7" fill="#fff"/>`)}<circle id="moon" cx="292" cy="54" r="14" fill="#fff3c9"/><rect id="morning" x="196" y="22" width="126" height="126" fill="url(#a2)" opacity="0"/><circle id="dawn" cx="258" cy="172" r="24" fill="#fff0a3"/><path d="M196 148v-22q34-22 64-4t62-10v36z" fill="#1d5a4e"/></g>
    <rect x="196" y="22" width="126" height="126" rx="12" fill="none" stroke="#f3e3ff" stroke-width="7"/><path d="M259 22v126M196 85h126" stroke="#f3e3ff" stroke-width="4"/><path d="M184 12q32 66-6 148h-12V12zM334 12q-32 66 6 148h20V12z" fill="#8b5cf6"/>
    <path d="M0 204h360v56H0z" fill="#8a5237"/><path d="M0 204h360v6H0z" fill="#c98556"/>
    <g id="ring">${[[-1, 48], [-1, 34], [1, 178], [1, 192]].map(([s, x], i) => `<path class="wave" d="M${x} 66q${s * 14} 22 0 44" stroke="#facc15" stroke-width="5" fill="none" stroke-linecap="round" opacity="0"/>`).join('')}</g>
    <g id="wecker"><path d="M82 190l-13 18M144 190l13 18" stroke="#8f1233" stroke-width="10" stroke-linecap="round"/><path d="M62 88q4-28 34-30zM164 88q-4-28-34-30z" fill="#facc15" stroke="#b7860b" stroke-width="3"/><path id="hammer" d="M113 76V54" stroke="#b7860b" stroke-width="6" stroke-linecap="round"/><circle id="hhead" cx="113" cy="52" r="7" fill="#facc15"/>
      <circle cx="113" cy="140" r="62" fill="url(#a3)"/><circle cx="113" cy="140" r="49" fill="#fffaf0"/>${many(12, i => `<circle cx="${113 + 42 * Math.sin(i * Math.PI / 6)}" cy="${140 - 42 * Math.cos(i * Math.PI / 6)}" r="${i % 3 ? 1.8 : 3.4}" fill="#33245e"/>`)}
      <path class="lid" d="M89 130q7 6 14 0M123 130q7 6 14 0" stroke="#33245e" stroke-width="3.5" fill="none" stroke-linecap="round"/><g id="awake" opacity="0"><circle cx="96" cy="129" r="5.5" fill="#33245e"/><circle cx="130" cy="129" r="5.5" fill="#33245e"/></g><path id="wmouth" d="M106 160q7 5 14 0" stroke="#33245e" stroke-width="3.5" fill="none" stroke-linecap="round"/><path id="h1" d="M113 140v-24" stroke="#33245e" stroke-width="5" stroke-linecap="round"/><path id="h2" d="M113 140v-36" stroke="#e11d48" stroke-width="3.5" stroke-linecap="round"/><circle cx="113" cy="140" r="4.5" fill="#33245e"/></g>
    <g fill="#d8ccff" font-family="sans-serif" font-weight="700"><text class="zz" x="164" y="80" font-size="16">z</text><text class="zz" x="172" y="66" font-size="21">z</text></g>`),
  idle() {
    gsap.set('#h1', { rotation: 60, svgOrigin: '113 140' });
    gsap.to('#h2', { rotation: 360, svgOrigin: '113 140', duration: 12, repeat: -1, ease: 'none' });
    gsap.to('#wecker', { scaleY: .97, scaleX: 1.02, transformOrigin: '50% 100%', duration: 1.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('.zz', { y: 12, opacity: 0 }, { y: -26, opacity: 1, duration: 1.5, stagger: { each: .5, repeat: -1 } });
    gsap.to('.star', { opacity: .2, duration: .9, stagger: { each: .15, repeat: -1, yoyo: true } });
  },
  win() {
    gsap.killTweensOf('#h2, .zz, #wecker');
    return gsap.timeline().set('.zz', { opacity: 0 }).to('#h1', { rotation: 540, svgOrigin: '113 140', duration: 1, ease: 'power2.inOut' }).to('#h2', { rotation: 1800, svgOrigin: '113 140', duration: 1, ease: 'power2.inOut' }, '<')
      .to('#morning', { opacity: 1, duration: 1 }, '<').to('#moon', { y: -50, duration: .8 }, '<').to('#dawn', { y: -92, duration: 1.1, ease: 'power2.out' }, '<.2')
      .set('.lid', { opacity: 0 }).set('#awake', { opacity: 1 }).to('#wmouth', { attr: { d: 'M100 156q13 20 26 0' }, duration: .12 })
      .to('#wecker', { y: -16, duration: .13, repeat: 7, yoyo: true, ease: 'power1.out' }, '<').fromTo('#wecker', { rotation: -6 }, { rotation: 6, svgOrigin: '113 200', duration: .05, repeat: 20, yoyo: true }, '<')
      .to('#hammer, #hhead', { x: 9, duration: .04, repeat: 25, yoyo: true }, '<').fromTo('.wave', { opacity: 1 }, { opacity: 0, duration: .2, repeat: 4 }, '<').to('#wecker', { rotation: 0, duration: .15 });
  },
  fail: () => gsap.timeline().to('#wecker', { rotation: -9, svgOrigin: '69 208', duration: .3, ease: 'power2.out' }).to('.zz', { scale: 1.8, duration: .3 }, '<').to('#wecker', { rotation: 0, svgOrigin: '69 208', duration: .6, ease: 'bounce.out' }).to('.zz', { scale: 1, duration: .2 })
};

// Rocket launch
const rocket = {
  art: svg(`<defs><linearGradient id="k1" x2="0" y2="1"><stop stop-color="#070a24"/><stop offset=".7" stop-color="#3b1d6e"/><stop offset="1" stop-color="#a8406f"/></linearGradient><linearGradient id="k2" x2="1"><stop stop-color="#fff"/><stop offset=".6" stop-color="#dfe6f7"/><stop offset="1" stop-color="#97a4c9"/></linearGradient><linearGradient id="k3" x2="0" y2="1"><stop stop-color="#fff8c9"/><stop offset=".4" stop-color="#ffb02e"/><stop offset="1" stop-color="#ff3b1f" stop-opacity="0"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#k1)"/>${many(46, i => `<circle class="sky" cx="${i * 67 % 360}" cy="${i * 41 % 170}" r="${.8 + i % 3 * .6}" fill="#fff"/>`)}
    <g id="planet"><circle cx="72" cy="62" r="25" fill="#f59e6c"/><path d="M50 52q20 8 43-2M48 68q24 9 47-1" stroke="#d9764a" stroke-width="5" fill="none"/><ellipse cx="72" cy="62" rx="42" ry="9" fill="none" stroke="#ffe0b0" stroke-width="4" transform="rotate(-18 72 62)"/></g><path id="comet" d="M300 24l-46 18" stroke="#fff" stroke-width="2.5" stroke-linecap="round" opacity="0"/>
    <path d="M0 214q90-22 180-8t180-6v60H0z" fill="#241445"/><path d="M110 212h140l14 48H96z" fill="#56608a"/><path d="M110 212h140v7H110z" fill="#8e9ac4"/>
    <g id="tower"><path d="M244 212V74M266 212V74" stroke="#e2554f" stroke-width="5"/>${many(7, i => `<path d="M244 ${84 + i * 19}l22 17M266 ${84 + i * 19}l-22 17" stroke="#e2554f" stroke-width="2.5"/>`)}<path id="bridge" d="M246 112h-38" stroke="#e2554f" stroke-width="7"/><circle class="beacon" cx="255" cy="68" r="5" fill="#ff5d5d"/></g>
    <g id="ship"><path id="flame" d="M162 198q-6 30 18 62 24-32 18-62z" fill="url(#k3)" opacity="0"/><path d="M152 158l-24 34v18l28-12zM208 158l24 34v18l-28-12z" fill="#e11d48"/><path d="M180 36c27 25 34 64 30 110l-8 54h-44l-8-54c-4-46 3-85 30-110z" fill="url(#k2)"/><path d="M180 36c13 12 21 27 26 44h-52c5-17 13-32 26-44z" fill="#e11d48"/><rect x="164" y="198" width="32" height="10" rx="3" fill="#4b5578"/>
      <circle cx="180" cy="116" r="20" fill="#4b5578"/><circle cx="180" cy="116" r="15" fill="#8fe0ff"/><circle cx="180" cy="120" r="9.5" fill="#f5c19b"/><path d="M170 117q10-14 20 0z" fill="#5b3420"/><circle cx="176.500" cy="121" r="1.6" fill="#222"/><circle cx="183.500" cy="121" r="1.6" fill="#222"/><path id="pilot" d="M177 125q3 2 6 0" stroke="#222" stroke-width="1.4" fill="none"/><path d="M180 158v36" stroke="#e11d48" stroke-width="7" stroke-linecap="round"/></g>
    <g id="smoke">${many(22, i => `<circle class="puff" cx="180" cy="216" r="${13 + i % 5 * 4}" fill="${['#fff', '#dcd6ee', '#ffd3a8'][i % 3]}" opacity="0"/>`)}</g>`),
  idle() {
    gsap.to('.sky', { opacity: .2, duration: .8, stagger: { each: .07, repeat: -1, yoyo: true } });
    gsap.to('.beacon', { opacity: .15, duration: .45, repeat: -1, yoyo: true });
    gsap.to('#planet', { y: 8, rotation: 5, transformOrigin: '50% 50%', duration: 3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('#comet', { x: 60, y: -24, opacity: 1 }, { x: -220, y: 86, opacity: 0, duration: 1, repeat: -1, repeatDelay: 2.6, ease: 'power1.in' });
    gsap.to('#ship', { x: .9, duration: .06, repeat: -1, yoyo: true });
  },
  win: () => gsap.timeline().to('#bridge', { scaleX: .15, transformOrigin: '100% 50%', duration: .3 }).to('#pilot', { attr: { d: 'M174 124q6 8 12 0' }, duration: .1 }, '<').set('#flame', { opacity: 1 })
    .fromTo('#flame', { scaleY: .2 }, { scaleY: 1, transformOrigin: '50% 0%', duration: .3 }).to('#scene svg', { x: 3, duration: .04, repeat: 25, yoyo: true }, '<')
    .fromTo('.puff', { opacity: .95, scale: .3, transformOrigin: '50% 50%' }, { x: i => (i % 2 ? 1 : -1) * rnd(20, 170), y: () => rnd(-34, 18), scale: () => rnd(1.2, 2.5), duration: 1, stagger: .025, ease: 'power2.out' }, '<')
    .to('#ship', { y: -340, duration: 1.45, ease: 'power3.in' }, '<.3').to('#flame', { scaleY: 1.7, duration: .6 }, '<.3').to('.puff', { opacity: 0, duration: .6 }, '-=.25').set('#scene svg', { x: 0 }),
  fail: () => gsap.timeline().set('.puff', { x: 0, y: 0, scale: .4, transformOrigin: '50% 50%' }).to('#ship', { rotation: 4, svgOrigin: '180 210', duration: .06, repeat: 9, yoyo: true })
    .fromTo('.puff', { opacity: .8 }, { x: () => rnd(-70, 70), y: () => rnd(-50, 0), scale: 1, opacity: 0, duration: .8, stagger: .015 }, '<').set('#ship', { rotation: 0 }).set('.puff', { x: 0, y: 0 })
};

// Too bright to sleep
const lamp = {
  art: svg(`<defs><linearGradient id="l1" x2="0" y2="1"><stop stop-color="#e9a15b"/><stop offset="1" stop-color="#a5553f"/></linearGradient><radialGradient id="l2"><stop stop-color="#fffbe0"/><stop offset=".35" stop-color="#ffe37a" stop-opacity=".75"/><stop offset="1" stop-color="#ffe37a" stop-opacity="0"/></radialGradient><linearGradient id="l3" x2="0" y2="1"><stop stop-color="#5aa0ff"/><stop offset="1" stop-color="#2a4fc0"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#l1)"/><rect x="40" y="22" width="98" height="82" rx="8" fill="#15204f" stroke="#7a3b2b" stroke-width="7"/><path d="M89 22v82" stroke="#7a3b2b" stroke-width="4"/><path d="M118 38a15 15 0 1 0 8 24 13 13 0 0 1-8-24z" fill="#fff3c9"/>${[[58, 42], [72, 70], [104, 84], [60, 88], [78, 38]].map(([x, y]) => `<circle class="nstar" cx="${x}" cy="${y}" r="2" fill="#fff"/>`).join('')}
    <path d="M0 222h360v38H0z" fill="#6d3426"/><path d="M24 112q0-14 14-14h8q14 0 14 14v122H24z" fill="#7a3b2b"/><rect x="36" y="176" width="226" height="46" rx="10" fill="#fff0dc"/><rect x="48" y="146" width="84" height="38" rx="17" fill="#fff"/>
    <g id="bear"><circle cx="76" cy="118" r="13" fill="#8a5a3b"/><circle cx="122" cy="118" r="13" fill="#8a5a3b"/><circle cx="76" cy="118" r="6" fill="#e2b48c"/><circle cx="122" cy="118" r="6" fill="#e2b48c"/><circle cx="99" cy="142" r="33" fill="#a06c48"/><ellipse cx="99" cy="154" rx="15" ry="11" fill="#e2b48c"/><ellipse cx="99" cy="149" rx="5" ry="3.5" fill="#3b2116"/>
      <g id="bopen"><circle cx="86" cy="136" r="7" fill="#fff"/><circle cx="112" cy="136" r="7" fill="#fff"/><circle class="bpup" cx="88" cy="136" r="3.2" fill="#2a1710"/><circle class="bpup" cx="114" cy="136" r="3.2" fill="#2a1710"/><path d="M78 125l14 5M120 125l-14 5" stroke="#4b2a1a" stroke-width="4" stroke-linecap="round"/></g><path id="bshut" d="M79 137q7 6 14 0M105 137q7 6 14 0" stroke="#3b2116" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0"/><path id="bmouth" d="M92 161q7-5 14 0" stroke="#3b2116" stroke-width="2.5" fill="none" stroke-linecap="round"/></g>
    <path id="blanket" d="M62 176q40-20 90-8t116 2v50H62z" fill="url(#l3)"/><path d="M62 178q40-20 90-8t116 2v12q-66 6-116-4t-90 10z" fill="#a9cdff"/>
    <g transform="translate(-14 0)"><rect x="282" y="176" width="66" height="62" rx="5" fill="#7a3b2b"/><rect x="290" y="188" width="50" height="18" rx="3" fill="#95503a"/><circle cx="315" cy="197" r="3" fill="#facc15"/><circle id="glow" cx="302" cy="122" r="125" fill="url(#l2)"/><path d="M302 122v46M286 174h32" stroke="#3c2a5e" stroke-width="7" stroke-linecap="round"/><path id="cord" d="M314 126v24" stroke="#fff" stroke-width="2.5"/><circle id="knob" cx="314" cy="152" r="4" fill="#fff"/><path id="shade" d="M284 86h36l16 42h-68z" fill="#ffd95a"/></g>
    <rect id="night" width="360" height="260" fill="#070b2b" opacity="0"/><g fill="#c9d6ff" font-family="sans-serif" font-weight="700" opacity="0" id="snore"><text class="zs" x="138" y="122" font-size="18">z</text><text class="zs" x="152" y="104" font-size="24">z</text><text class="zs" x="170" y="84" font-size="31">Z</text></g>`),
  idle() {
    gsap.to('#glow', { scale: 1.08, transformOrigin: '50% 50%', duration: 1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.bpup', { x: 3, duration: .3, repeat: -1, yoyo: true, repeatDelay: 1.1 });
    gsap.to('#blanket', { scaleY: 1.06, transformOrigin: '50% 100%', duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#bear', { rotation: -4, svgOrigin: '99 176', duration: .9, repeat: -1, yoyo: true, repeatDelay: .4, ease: 'sine.inOut' });
    gsap.to('.nstar', { opacity: .2, duration: .7, stagger: { each: .2, repeat: -1, yoyo: true } });
  },
  win() {
    gsap.killTweensOf('#glow, .bpup, #bear');
    return gsap.timeline().to('#cord', { scaleY: 1.6, transformOrigin: '50% 0%', duration: .16 }).to('#knob', { y: 14, duration: .16 }, '<').to('#glow', { opacity: 0, duration: .06 }).to('#night', { opacity: .62, duration: .12 }, '<').to('#shade', { fill: '#8c84b8', duration: .06 }, '<')
      .to('#cord', { scaleY: 1, duration: .5, ease: 'elastic.out(1,.3)' }).to('#knob', { y: 0, duration: .5, ease: 'elastic.out(1,.3)' }, '<').set('#bopen', { opacity: 0 }, '<.25').set('#bshut', { opacity: 1 }, '<').to('#bmouth', { attr: { d: 'M90 159q9 8 18 0' }, duration: .2 }, '<').to('#bear', { rotation: 7, svgOrigin: '99 176', duration: .6, ease: 'sine.out' }, '<')
      .set('#snore', { opacity: 1 }, '<').fromTo('.zs', { y: 18, x: -8, opacity: 0 }, { y: -8, x: 6, opacity: 1, duration: .55, stagger: .22, ease: 'sine.out' }, '<');
  },
  fail: () => gsap.timeline().to('#glow', { scale: 2, opacity: 1, transformOrigin: '50% 50%', duration: .1, repeat: 5, yoyo: true }).to('#bear', { x: 4, duration: .05, repeat: 9, yoyo: true }, '<').to('#glow', { scale: 1, duration: .2 }).set('#bear', { x: 0 })
};

// Building a snowman
const kid = (x, coat, hat, id) => `<g id="${id}"><ellipse cx="${x}" cy="236" rx="22" ry="4" fill="#7fa3cf" opacity=".6"/><path d="M${x - 7} 214v19M${x + 7} 214v19" stroke="#31406b" stroke-width="9" stroke-linecap="round"/><path d="M${x - 18} 220q0-38 18-38t18 38z" fill="${coat}"/><path class="karm" d="M${x - 13} 196l-14 10M${x + 13} 196l14 10" stroke="${coat}" stroke-width="9" stroke-linecap="round"/><circle cx="${x}" cy="172" r="15" fill="#f8cba6"/><path d="M${x - 16} 168q2-19 16-19t16 19z" fill="${hat}"/><circle cx="${x}" cy="148" r="5" fill="#fff"/><circle cx="${x - 5}" cy="173" r="1.900" fill="#333"/><circle cx="${x + 5}" cy="173" r="1.900" fill="#333"/><path d="M${x - 4} 179q4 4 8 0" stroke="#a5483b" stroke-width="2" fill="none"/></g>`;
const snowman = {
  art: svg(`<defs><linearGradient id="s1" x2="0" y2="1"><stop stop-color="#3f9be8"/><stop offset="1" stop-color="#cfeaff"/></linearGradient><radialGradient id="s2" cx=".35" cy=".3"><stop stop-color="#fff"/><stop offset="1" stop-color="#bdd7f3"/></radialGradient></defs>
    <rect width="360" height="260" fill="url(#s1)"/><circle cx="290" cy="46" r="20" fill="#fff6c4"/><path d="M0 150l70-64 52 48 58-70 72 76 44-36 64 50v60H0z" fill="#8dbbe6"/><path d="M180 64l-20 24 12-4 10 9 8-9 12 5zM70 86L54 101l12-2 8 7 12-7z" fill="#fff"/>
    ${[30, 74, 296, 336].map((x, i) => `<path d="M${x} ${116 + i % 2 * 12}l-22 36h10l-15 28h54l-15-28h10z" fill="#1f6b5c"/><path d="M${x} ${116 + i % 2 * 12}l-11 18 11-4 11 4z" fill="#fff"/>`).join('')}<path d="M0 186q90-22 190-8t170-6v88H0z" fill="#f3f9ff"/><path d="M0 222q120-16 360 0v38H0z" fill="#dcebfa"/>
    <ellipse cx="180" cy="238" rx="56" ry="6" fill="#a9c6e6"/><circle id="b1" cx="180" cy="202" r="37" fill="url(#s2)"/><circle id="b2" cx="180" cy="146" r="27" fill="url(#s2)"/><g id="b3"><circle cx="180" cy="104" r="20" fill="url(#s2)"/></g>
    <g id="sface" opacity="0"><circle cx="173" cy="100" r="2.800" fill="#222"/><circle cx="187" cy="100" r="2.800" fill="#222"/><path d="M172 112q8 6 16 0" stroke="#222" stroke-width="2.500" fill="none" stroke-linecap="round"/><circle cx="180" cy="138" r="3" fill="#222"/><circle cx="180" cy="152" r="3" fill="#222"/></g><path id="carrot" d="M180 102l24 5-24 4z" fill="#f97316" opacity="0"/><g id="twigs" opacity="0"><path d="M156 142l-32-18m11 6l-3-11" stroke="#6b4226" stroke-width="4" stroke-linecap="round" fill="none"/><path d="M204 142l32-18m-11 6l3-11" stroke="#6b4226" stroke-width="4" stroke-linecap="round" fill="none"/></g><path id="shawl" d="M161 119q19 10 38 0v8q-8 4-12 4l3 22h-10l-3-21q-9-1-16-5z" fill="#e11d48" opacity="0"/><g id="tophat" opacity="0"><rect x="165" y="60" width="30" height="27" rx="3" fill="#232845"/><path d="M165 78h30v7h-30z" fill="#e11d48"/><rect x="156" y="84" width="48" height="6" rx="3" fill="#232845"/></g>
    ${kid(84, '#f97316', '#8b5cf6', 'k1')}${kid(276, '#10b981', '#e11d48', 'k2')}${many(34, i => `<circle class="flake" cx="${i * 11}" cy="-6" r="${1.4 + i % 3}" fill="#fff"/>`)}`),
  idle() {
    gsap.set('#b2', { x: -44, y: 74 }); gsap.set('#b3', { x: 52, y: 116 });
    $$('.flake').forEach(e => gsap.fromTo(e, { y: 0, x: 0 }, { y: 270, x: rnd(-30, 30), duration: rnd(3, 6), delay: -rnd(0, 6), repeat: -1, ease: 'none' }));
    gsap.to('#k1, #k2', { y: -7, duration: .32, repeat: -1, yoyo: true, stagger: .2, ease: 'power1.out' });
  },
  win: () => gsap.timeline().to('#b2', { y: -70, duration: .35, ease: 'power2.out' }).to('#b2', { x: 0, duration: .5, ease: 'none' }, 0).to('#b2', { y: 0, duration: .4, ease: 'bounce.out' }, .35)
    .to('#b3', { y: -60, duration: .35, ease: 'power2.out' }, .4).to('#b3', { x: 0, duration: .5, ease: 'none' }, .4).to('#b3', { y: 0, duration: .4, ease: 'bounce.out' }, .75)
    .fromTo('#sface', { opacity: 0 }, { opacity: 1, duration: .1 }, 1.15).fromTo('#carrot', { opacity: 1, x: 190 }, { x: 0, duration: .25, ease: 'power3.in' }, 1.15).fromTo('#twigs', { opacity: 1, scaleX: 0, svgOrigin: '180 140' }, { scaleX: 1, svgOrigin: '180 140', duration: .5, ease: 'elastic.out(1,.4)' }, 1.3).fromTo('#shawl', { opacity: 0, y: -24 }, { opacity: 1, y: 0, duration: .25 }, 1.35).fromTo('#tophat', { opacity: 1, y: -110, rotation: -50, transformOrigin: '50% 50%' }, { y: 0, rotation: 0, duration: .6, ease: 'bounce.out' }, 1.4)
    .to('#k1, #k2', { y: -30, duration: .22, repeat: 5, yoyo: true, ease: 'power2.out', overwrite: true }, 1.45),
  fail: () => gsap.timeline().to('#b2', { y: -20, x: 0, duration: .4, ease: 'power2.out' }).to('#b2', { x: -120, y: 74, duration: .55, ease: 'bounce.out' }).to('#b2', { x: -44, duration: .5, ease: 'power1.inOut' })
};

// Football goal
const goal = {
  art: svg(`<defs><linearGradient id="g1" x2="0" y2="1"><stop stop-color="#0b1c4d"/><stop offset="1" stop-color="#2f62b5"/></linearGradient><linearGradient id="g2" x2="0" y2="1"><stop stop-color="#3fb950"/><stop offset="1" stop-color="#126b34"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#g1)"/><path d="M0 70h360v66H0z" fill="#14265c"/>${many(78, i => `<circle class="fan" cx="${6 + i % 26 * 14}" cy="${84 + (i / 26 | 0) * 17}" r="5.500" fill="${['#facc15', '#f87171', '#e5e7eb', '#38bdf8', '#34d399'][i * 7 % 5]}" opacity=".85"/>`)}
    ${[40, 320].map(x => `<path d="M${x} 70V22" stroke="#8fa3d6" stroke-width="5"/><rect x="${x - 25}" y="10" width="50" height="17" rx="4" fill="#dfe8ff"/><path class="beam" d="M${x - 22} 27h44l${x < 180 ? 130 : -70} 180h-${170}z" fill="#fff" opacity=".07"/>`).join('')}
    <path d="M0 132h360v14H0z" fill="#e11d48"/><path d="M0 146h360v114H0z" fill="url(#g2)"/>${many(4, i => `<path d="M${i * 104 - 20} 146h52l-24 114h-70z" fill="#fff" opacity=".06"/>`)}<path d="M30 184h300" stroke="#fff" stroke-width="3" opacity=".8"/>
    <g id="net" stroke="#fff" stroke-width="1.300" opacity=".75">${many(15, i => `<path d="M${76 + i * 15} 58v126"/>`)}${many(9, i => `<path d="M74 ${64 + i * 15}h212"/>`)}</g><path d="M72 186V56h216v130" stroke="#fff" stroke-width="8" fill="none" stroke-linejoin="round"/>
    <g id="keeper"><ellipse cx="180" cy="190" rx="26" ry="4" fill="#0a4422" opacity=".6"/><path d="M172 158l-8 28M188 158l8 28" stroke="#1f2937" stroke-width="10" stroke-linecap="round"/><path d="M162 118q18-9 36 0l-3 44h-30z" fill="#facc15"/><path id="arms" d="M164 124l-22 14M196 124l22 14" stroke="#facc15" stroke-width="10" stroke-linecap="round"/><circle cx="141" cy="139" r="7" fill="#f97316"/><circle cx="219" cy="139" r="7" fill="#f97316"/><circle cx="180" cy="100" r="15" fill="#f5c19b"/><path d="M165 98q1-17 15-17t15 17q-14-8-30 0z" fill="#3b2116"/><circle cx="175" cy="102" r="2" fill="#222"/><circle cx="185" cy="102" r="2" fill="#222"/></g>
    <g id="ball"><circle cx="180" cy="222" r="17" fill="#fff"/><path d="M180 213l9 6.500-3.400 10.500h-11.200L171 219.500z" fill="#1f2937"/><path d="M180 213v-8M189 219.500l8-2.500M185.600 230l5 7M174.400 230l-5 7M171 219.500l-8-2.500" stroke="#1f2937" stroke-width="2.500"/></g>
    ${many(34, i => `<rect class="conf" x="${i * 11}" y="-12" width="7" height="11" rx="1" fill="${['#facc15', '#f472b6', '#38bdf8', '#34d399'][i % 4]}"/>`)}`),
  idle() {
    gsap.to('#keeper', { x: 22, duration: .65, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.fan', { y: -5, duration: .3, stagger: { each: .025, repeat: -1, yoyo: true } });
    gsap.to('#ball', { y: -5, duration: .4, repeat: -1, yoyo: true, ease: 'power1.out' });
    gsap.to('.beam', { opacity: .13, duration: 1, repeat: -1, yoyo: true });
  },
  win() {
    gsap.killTweensOf('#ball, #keeper');
    return gsap.timeline().to('#ball', { x: 78, duration: .6, ease: 'sine.out' }).to('#ball', { y: -142, duration: .6, ease: 'power2.out' }, '<').to('#ball', { scale: .55, rotation: 620, transformOrigin: '50% 50%', duration: .6 }, '<')
      .to('#keeper', { x: -62, y: 14, rotation: -68, transformOrigin: '50% 50%', duration: .5, ease: 'power2.out' }, .12).to('#net', { scaleX: 1.07, scaleY: .96, svgOrigin: '180 60', duration: .12, repeat: 3, yoyo: true }, .58)
      .to('#ball', { y: -48, duration: .7, ease: 'bounce.out' }, .75).fromTo('.conf', { y: 0 }, { y: 290, x: () => rnd(-50, 50), rotation: () => rnd(200, 800), duration: () => rnd(.9, 1.6), ease: 'power1.in' }, .65);
  },
  fail: () => gsap.timeline().to('#ball', { x: -106, y: -90, rotation: -300, scale: .6, transformOrigin: '50% 50%', duration: .4, ease: 'power2.out', overwrite: true }).to('#net', { x: 3, duration: .05, repeat: 5, yoyo: true }).to('#ball', { x: 0, y: 0, rotation: 0, scale: 1, duration: .8, ease: 'bounce.out' }, '<')
};

// Catching a huge fish
const fishing = {
  art: svg(`<defs><linearGradient id="f1" x2="0" y2="1"><stop stop-color="#ff9a6b"/><stop offset="1" stop-color="#ffe6a8"/></linearGradient><linearGradient id="f2" x2="0" y2="1"><stop stop-color="#16a0b8"/><stop offset="1" stop-color="#083a5c"/></linearGradient><linearGradient id="f3" x2="0" y2="1"><stop stop-color="#5eead4"/><stop offset=".55" stop-color="#14b8a6"/><stop offset="1" stop-color="#fef3c7"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#f1)"/><circle cx="256" cy="106" r="40" fill="#fff5cf"/><path d="M0 148l52-40 44 32 34-20 60 38zM230 150l58-34 72 36z" fill="#d7756b" opacity=".65"/>${[[60, 40], [92, 54], [300, 34]].map(([x, y]) => `<path class="bird" d="M${x - 11} ${y}q6-8 11 0 5-8 11 0" stroke="#7a3b45" stroke-width="3" fill="none" stroke-linecap="round"/>`).join('')}
    <path d="M0 150h360v110H0z" fill="url(#f2)"/>
    <g id="boot" opacity="0"><path d="M260 168h24v30q22 2 24 18h-48z" fill="#7a4424"/><path d="M256 214h54v7h-54z" fill="#33190c"/><path d="M256 164h32v8h-32z" fill="#a5673f"/></g>
    <g id="bigfish" opacity="0"><path d="M214 186l-30-24q-4 24 4 46z" fill="#0d9488"/><path d="M200 186q28-34 68-26 30 6 40 28-12 22-42 26-38 4-66-28z" fill="url(#f3)"/><path d="M246 160q12-22 34-12l-8 16z" fill="#0d9488"/><path d="M244 188q-16 12-8 24 14-4 20-16z" fill="#0d9488"/>${many(5, i => `<path d="M${226 + i * 10} 176q7 8 0 16" stroke="#0f766e" stroke-width="2" fill="none"/>`)}<circle cx="286" cy="180" r="8" fill="#fff"/><circle cx="288" cy="180" r="4" fill="#111"/><path d="M300 196q-8 1-12-4" stroke="#0f766e" stroke-width="3" fill="none" stroke-linecap="round"/></g>
    <g id="kahn"><g id="fisher"><path d="M92 166v-34q14-14 32 0v34z" fill="#e11d48"/><circle cx="109" cy="110" r="17" fill="#f5c19b"/><path d="M92 114q2 18 17 18t17-18q-8 6-17 6t-17-6z" fill="#fff"/><path d="M84 104h50q-6-9-11-9-2-13-14-13t-14 13q-5 0-11 9z" fill="#facc15"/><circle cx="115" cy="109" r="2" fill="#222"/><circle cx="104" cy="109" r="2" fill="#222"/><g id="rod"><path d="M112 144l26-8" stroke="#b5123a" stroke-width="10" stroke-linecap="round"/><path id="pole" d="M128 142Q180 100 226 72" stroke="#6b3a1e" stroke-width="5" fill="none" stroke-linecap="round"/></g></g><path d="M40 156h142q-8 36-34 40H76q-28-4-36-40z" fill="#8a4a26"/><path d="M36 152h150v10H36z" fill="#d08a57"/></g>
    <path id="line" d="M226 72L258 160" stroke="#fff" stroke-width="1.800"/><g id="float"><circle cx="258" cy="162" r="7" fill="#fff"/><path d="M251 162a7 7 0 0 1 14 0z" fill="#e11d48"/></g>
    <path class="sea" d="M-40 182q20-12 40 0t40 0 40 0 40 0 40 0 40 0 40 0 40 0 40 0 40 0v90H-40z" fill="#0f7f9f" opacity=".75"/><path class="sea" d="M-40 206q20-12 40 0t40 0 40 0 40 0 40 0 40 0 40 0 40 0 40 0 40 0v70H-40z" fill="#0a5a80" opacity=".85"/><g>${many(18, i => `<circle class="spray" cx="256" cy="176" r="${2.5 + i % 3 * 1.5}" fill="#dff8ff" opacity="0"/>`)}</g>`),
  idle() {
    gsap.to('#kahn', { rotation: 2.5, svgOrigin: '110 180', duration: 1.5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('.sea', { x: 0 }, { x: i => i ? 40 : -20, duration: 2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#float', { y: 7, duration: .7, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.bird', { x: 34, y: -6, duration: 4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win() {
    gsap.killTweensOf('#float');
    return gsap.timeline().to('#float', { y: 22, duration: .14, repeat: 3, yoyo: true }).to('#pole', { attr: { d: 'M128 142Q196 92 222 124' }, duration: .3 }).to('#line', { attr: { d: 'M222 124L262 186' }, duration: .3 }, '<').set('#float', { opacity: 0 }).set('#bigfish', { opacity: 1, y: 74 })
      .to('#bigfish', { y: -92, x: -18, rotation: -24, transformOrigin: '50% 50%', duration: .6, ease: 'power2.out' }).to('#line', { opacity: 0, duration: .05 }, '<').to('#pole', { attr: { d: 'M128 142Q180 100 226 72' }, duration: .4, ease: 'back.out(3)' }, '<')
      .fromTo('.spray', { opacity: 1, x: 0, y: 0 }, { x: () => rnd(-85, 75), y: () => rnd(-105, -20), duration: .45, ease: 'power2.out' }, '<').to('.spray', { y: 40, opacity: 0, duration: .4, ease: 'power2.in' }).to('#bigfish', { rotation: 10, duration: .14, repeat: 5, yoyo: true }, '<').to('#fisher', { y: -16, duration: .16, repeat: 5, yoyo: true, ease: 'power1.out' }, '<');
  },
  fail: () => gsap.timeline().set('#boot', { opacity: 1, y: 50 }).to('#boot', { y: -66, duration: .5, ease: 'back.out(1.6)' }).to('#boot', { rotation: 14, svgOrigin: '272 168', duration: .14, repeat: 3, yoyo: true }).to('#boot', { y: 80, duration: .4, ease: 'power2.in' }).set('#boot', { opacity: 0, rotation: 0 })
};

// Relaxing on the beach
const beach = {
  art: svg(`<defs><linearGradient id="e1" x2="0" y2="1"><stop stop-color="#1fa8f0"/><stop offset="1" stop-color="#b5f0ff"/></linearGradient><linearGradient id="e2" x2="0" y2="1"><stop stop-color="#0fb5c4"/><stop offset="1" stop-color="#5fe3d0"/></linearGradient><linearGradient id="e3" x2="0" y2="1"><stop stop-color="#ffe3a0"/><stop offset="1" stop-color="#eeb35c"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#e1)"/><g class="cl" fill="#fff" opacity=".9"><circle cx="66" cy="50" r="13"/><circle cx="84" cy="43" r="17"/><circle cx="103" cy="51" r="12"/><rect x="54" y="50" width="60" height="13" rx="6"/></g>
    <g id="suna"><g id="rays">${many(12, i => `<path d="M${180 + 43 * Math.cos(i * Math.PI / 6)} ${68 + 43 * Math.sin(i * Math.PI / 6)}L${180 + 55 * Math.cos(i * Math.PI / 6)} ${68 + 55 * Math.sin(i * Math.PI / 6)}" stroke="#ffe25e" stroke-width="7" stroke-linecap="round"/>`)}</g><circle cx="180" cy="68" r="35" fill="#ffd53d"/><circle cx="168" cy="64" r="4" fill="#7a4a00"/><circle cx="192" cy="64" r="4" fill="#7a4a00"/><path id="sunm" d="M171 80q9 5 18 0" stroke="#7a4a00" stroke-width="3.500" fill="none" stroke-linecap="round"/><g id="shades" opacity="0"><path d="M148 57h64" stroke="#16182b" stroke-width="5"/><path d="M152 57h25v7q0 10-12 10t-13-10zM183 57h25v7q0 10-13 10t-12-10z" fill="#16182b"/><path d="M157 61l7 7M188 61l7 7" stroke="#fff" stroke-width="2.500" opacity=".7"/></g></g>
    <path d="M0 136h360v60H0z" fill="url(#e2)"/><g id="sail"><path d="M60 140h44l-9 11H68z" fill="#e11d48"/><path d="M82 138V100l22 36z" fill="#fff"/><path d="M79 138v-30l-16 28z" fill="#ffe4e6"/></g><path class="surf" d="M-30 176q30-14 60 0t60 0 60 0 60 0 60 0 60 0 60 0v90H-30z" fill="#fff" opacity=".85"/><path d="M0 192q90-14 180-4t180-6v78H0z" fill="url(#e3)"/>
    <g id="palm"><path d="M312 232q-4-70 14-118" stroke="#9a5d2e" stroke-width="13" fill="none" stroke-linecap="round"/><g id="leaves" fill="#12a150"><path d="M326 112q-36-30-76-6 40-2 76 6zM326 112q-24-46-60-42 36 12 60 42zM326 112q4-40 38-50-18 26-38 50zM326 112q-46-4-60 34 26-26 60-34zM326 112q26-16 44 4-22-2-44-4z"/></g><circle cx="320" cy="120" r="6" fill="#7a4424"/><circle cx="332" cy="121" r="6" fill="#7a4424"/></g>
    <g id="crab"><ellipse cx="150" cy="236" rx="42" ry="5" fill="#b87c33" opacity=".5"/><path class="claw" d="M118 212q-22-8-18-28" stroke="#ef4444" stroke-width="7" fill="none" stroke-linecap="round"/><path class="claw" d="M182 212q22-8 18-28" stroke="#ef4444" stroke-width="7" fill="none" stroke-linecap="round"/><circle class="claw" cx="99" cy="178" r="11" fill="#ef4444"/><circle class="claw" cx="201" cy="178" r="11" fill="#ef4444"/><path d="M124 224l-14 11M132 229l-8 9M176 224l14 11M168 229l8 9" stroke="#dc2626" stroke-width="5" stroke-linecap="round"/><ellipse cx="150" cy="214" rx="36" ry="21" fill="#f87171"/><path d="M140 198v-12M160 198v-12" stroke="#f87171" stroke-width="5"/><circle cx="140" cy="182" r="7" fill="#fff"/><circle cx="160" cy="182" r="7" fill="#fff"/><circle cx="141" cy="183" r="3" fill="#222"/><circle cx="161" cy="183" r="3" fill="#222"/><path id="cmouth" d="M140 216q10 6 20 0" stroke="#7f1d1d" stroke-width="3" fill="none" stroke-linecap="round"/></g>
    <g id="drink"><path d="M232 204h30l-5 32h-20z" fill="#fff" opacity=".8"/><path d="M234 212h26l-4 22h-18z" fill="#fb923c"/><path d="M250 212l10-28" stroke="#e11d48" stroke-width="3.500"/><circle cx="234" cy="204" r="8" fill="#facc15"/></g>
    <g id="storm" opacity="0"><g fill="#5b6b85"><circle cx="152" cy="62" r="24"/><circle cx="184" cy="50" r="32"/><circle cx="216" cy="64" r="24"/><rect x="130" y="60" width="108" height="27" rx="13"/></g>${many(8, i => `<path class="sd" d="M${140 + i * 12} 94l-4 15" stroke="#e0f2fe" stroke-width="3" stroke-linecap="round"/>`)}</g>`),
  idle() {
    gsap.to('#rays', { rotation: 360, svgOrigin: '180 68', duration: 16, repeat: -1, ease: 'none' });
    gsap.to('.surf', { x: 22, y: 7, duration: 1.6, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#leaves', { rotation: 5, svgOrigin: '326 112', duration: 1.3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#sail', { x: 60, rotation: 4, transformOrigin: '50% 100%', duration: 5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.claw', { y: -4, duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' }); gsap.to('.cl', { x: 26, duration: 6, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win: () => gsap.timeline().fromTo('#shades', { opacity: 1, y: -100, rotation: -40, transformOrigin: '50% 50%' }, { y: 0, rotation: 0, duration: .6, ease: 'bounce.out' }).to('#sunm', { attr: { d: 'M166 78q14 16 28 0' }, duration: .15 }, .4).to('#suna', { scale: 1.16, svgOrigin: '180 68', duration: .5, ease: 'elastic.out(1,.4)' }, .4)
    .to('#cmouth', { attr: { d: 'M136 214q14 15 28 0' }, duration: .15 }, .4).to('#crab', { x: 22, duration: .22, repeat: 5, yoyo: true, ease: 'sine.inOut' }, .5).to('#crab', { y: -12, duration: .11, repeat: 11, yoyo: true }, .5).to('#drink', { rotation: -13, svgOrigin: '247 236', duration: .22, repeat: 5, yoyo: true }, .5),
  fail: () => gsap.timeline().fromTo('#storm', { opacity: 0, x: 130 }, { opacity: 1, x: 0, duration: .4, ease: 'power2.out' }).fromTo('.sd', { y: 0 }, { y: 100, duration: .3, stagger: .03, repeat: 2, ease: 'none' }).to('#crab', { y: 8, duration: .2, repeat: 1, yoyo: true }, '<').to('#storm', { opacity: 0, x: -130, duration: .4 })
};

// Flipping a pancake
const kitchen = {
  art: svg(`<defs><linearGradient id="q1" x2="0" y2="1"><stop stop-color="#ffcf87"/><stop offset="1" stop-color="#f08a5d"/></linearGradient><linearGradient id="q2" x2="0" y2="1"><stop stop-color="#ffe3a1"/><stop offset="1" stop-color="#d98a32"/></linearGradient><linearGradient id="q3" x2="0" y2="1"><stop stop-color="#2d6a7a"/><stop offset="1" stop-color="#143743"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#q1)"/>${many(40, i => `<rect x="${i % 10 * 38 - 8}" y="${(i / 10 | 0) * 38 + 12}" width="34" height="34" rx="4" fill="#fff" opacity="${.08 + (i * 7 % 3) * .05}"/>`)}
    <path d="M20 30h118" stroke="#7a3f25" stroke-width="7" stroke-linecap="round"/>${[[38, '#e2554f'], [72, '#2d8c7a'], [106, '#f4f0e6']].map(([x, c], i) => `<g class="pot"><path d="M${x} 30v16" stroke="#4b2a1a" stroke-width="4"/><path d="M${x - 14} 46h28v${14 + i * 3}q0 8-8 8h-12q-8 0-8-8z" fill="${c}"/></g>`).join('')}
    <path d="M0 196h360v64H0z" fill="url(#q3)"/><path d="M0 190h360v10H0z" fill="#e9eef2"/>
    <g id="chef"><path d="M196 196q-2-58 48-58t50 58z" fill="#fff"/><path d="M228 142q16 14 32 0l-6 14h-20z" fill="#e11d48"/><circle cx="236" cy="170" r="3" fill="#9aa5b1"/><circle cx="236" cy="184" r="3" fill="#9aa5b1"/>
      <g id="chead"><circle cx="244" cy="110" r="30" fill="#f5c19b"/><circle cx="222" cy="118" r="6" fill="#f08a7a" opacity=".6"/><circle cx="266" cy="118" r="6" fill="#f08a7a" opacity=".6"/><circle class="ceye" cx="234" cy="106" r="3.6" fill="#2b1a12"/><circle class="ceye" cx="254" cy="106" r="3.6" fill="#2b1a12"/><ellipse cx="244" cy="114" rx="6" ry="5" fill="#e79c78"/><path d="M244 121q-8-6-20 4 12 6 20 0 8 6 20 0-12-10-20-4z" fill="#4b2a1a"/><path id="cmund" d="M238 130q6 2 12 0" stroke="#8a2f2a" stroke-width="3" fill="none" stroke-linecap="round"/>
        <g id="toque"><path d="M218 88q-20-6-14-24 6-14 22-10 6-16 20-14 16-2 20 12 18-4 20 12 2 18-16 24z" fill="#fff"/><path d="M217 82h54v14q-27-8-54 0z" fill="#e3e9ee"/></g></g></g>
    <g id="flames">${many(7, i => `<path class="gas" d="M${92 + i * 12} 196q-7-9 0-20 7 11 0 20z" fill="${i % 2 ? '#38bdf8' : '#facc15'}"/>`)}</g><path d="M78 196h104v7H78z" fill="#20272d"/>
    <path d="M210 160q-8 12-18 8" stroke="#dfe6ec" stroke-width="17" fill="none" stroke-linecap="round"/>
    <g id="pan"><path d="M166 170l34-6" stroke="#4b2a1a" stroke-width="10" stroke-linecap="round"/><path d="M72 164h104q-4 18-20 18H92q-16 0-20-18z" fill="#2b3138"/><ellipse cx="124" cy="164" rx="52" ry="7" fill="#454e57"/></g>
    <g id="pancake"><ellipse cx="124" cy="160" rx="38" ry="9" fill="url(#q2)"/><ellipse cx="124" cy="157" rx="33" ry="6" fill="#ffe9b8"/><circle cx="114" cy="156" r="2" fill="#c97a2b"/><circle cx="130" cy="158" r="2.4" fill="#c97a2b"/></g>
    <g fill="#5b5048">${many(7, i => `<circle class="burn" cx="${96 + i * 9}" cy="154" r="${9 + i % 3 * 4}" opacity="0"/>`)}</g>${many(8, i => `<g transform="translate(${124 + 78 * Math.cos(i * .785)} ${92 + 62 * Math.sin(i * .785)})"><path class="twink" d="M0-9l2.6 6.4L9 0l-6.4 2.6L0 9l-2.6-6.4L-9 0l6.4-2.6z" fill="#fff" opacity="0"/></g>`)}`),
  idle() {
    gsap.fromTo('.gas', { scaleY: .6 }, { scaleY: 1.25, transformOrigin: '50% 100%', duration: .18, stagger: { each: .04, repeat: -1, yoyo: true } });
    gsap.to('#pan, #pancake', { x: 5, duration: .35, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#toque', { skewX: 5, transformOrigin: '50% 100%', duration: .7, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.pot', { rotation: 5, transformOrigin: '50% 0%', duration: 1.1, stagger: { each: .2, repeat: -1, yoyo: true }, ease: 'sine.inOut' });
    gsap.to('.ceye', { keyframes: { scaleY: [1, .1, 1] }, transformOrigin: '50% 50%', duration: .18, repeat: -1, repeatDelay: 2 });
  },
  win: () => gsap.timeline().to('#pan, #pancake', { y: 12, duration: .18 })
    .to('#pan', { y: -14, rotation: -10, svgOrigin: '180 168', duration: .12 }).to('#pancake', { y: -120, duration: .5, ease: 'power2.out' }, '<').to('#pancake', { rotation: 900, scaleY: 1.5, transformOrigin: '50% 50%', duration: 1, ease: 'none' }, '<').to('#chead', { rotation: -14, svgOrigin: '244 140', duration: .3 }, '<')
    .to('#pan', { y: 0, rotation: 0, svgOrigin: '180 168', duration: .25 }, '<.15').to('#pancake', { y: 0, duration: .5, ease: 'power2.in' }, '<.35').set('#pancake', { rotation: 0 }).to('#pancake', { scaleY: .6, scaleX: 1.15, duration: .08 }).to('#pancake', { scaleY: 1, scaleX: 1, duration: .6, ease: 'elastic.out(1,.35)' })
    .to('#chead', { rotation: 0, svgOrigin: '244 140', duration: .2 }, '<').to('#cmund', { attr: { d: 'M232 128q12 14 24 0' }, duration: .15 }, '<').to('#toque', { y: -26, duration: .2, repeat: 1, yoyo: true, ease: 'power2.out' }, '<').fromTo('.twink', { opacity: 1, scale: 0, transformOrigin: '50% 50%' }, { scale: 1.8, opacity: 0, rotation: 90, duration: .7, stagger: .05 }, '<'),
  fail: () => gsap.timeline().fromTo('.burn', { opacity: .9, y: 0, x: 0, scale: .4, transformOrigin: '50% 50%' }, { y: () => rnd(-120, -60), x: () => rnd(-30, 40), scale: 2, opacity: 0, duration: .9, stagger: .05, ease: 'power1.out' }).to('#chef', { x: 6, duration: .07, repeat: 9, yoyo: true }, '<').to('#cmund', { attr: { d: 'M236 134q8-8 16 0' }, duration: .1 }, '<').to('#cmund', { attr: { d: 'M238 130q6 2 12 0' }, duration: .2 })
};

// Giraffe with a sore throat
const doctor = {
  art: svg(`<defs><linearGradient id="d1" x2="0" y2="1"><stop stop-color="#8ee3d6"/><stop offset="1" stop-color="#e9fbf4"/></linearGradient><linearGradient id="d2" x2="1"><stop stop-color="#ffd76a"/><stop offset="1" stop-color="#f0a92e"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#d1)"/><path d="M0 208h360v52H0z" fill="#4aa79b"/><path d="M0 208h360v6H0z" fill="#fff"/>
    <rect x="26" y="34" width="72" height="92" rx="6" fill="#fff" stroke="#3d8f85" stroke-width="5"/><g fill="#24524c" font-family="sans-serif" font-weight="700" text-anchor="middle"><text x="62" y="66" font-size="28">E</text><text x="62" y="88" font-size="17">F P</text><text x="62" y="104" font-size="12">T O Z</text><text x="62" y="117" font-size="8">L P E D</text></g>
    <g id="cross"><circle cx="304" cy="52" r="24" fill="#fff"/><path d="M298 38h12v8h8v12h-8v8h-12v-8h-8V46h8z" fill="#e11d48"/></g>
    <path d="M118 222q-6-46 62-46t62 46z" fill="#fff"/>
    <g id="giraffe"><path d="M146 216q-4-42 18-54l-8-74q0-18 22-18t24 18l2 76q20 12 16 52z" fill="url(#d2)"/>${[[170, 182, 10], [196, 194, 9], [168, 150, 7], [192, 156, 6]].map(([x, y, r]) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#b5651d"/>`).join('')}
      <g id="ghead"><path d="M166 42v-18M188 42V24" stroke="#e79d27" stroke-width="6" stroke-linecap="round"/><circle cx="166" cy="22" r="6" fill="#7a4424"/><circle cx="188" cy="22" r="6" fill="#7a4424"/><path d="M148 52l-24-12q0 18 22 22zM206 52l24-12q0 18-22 22z" fill="#f0a92e"/><path d="M146 58q0-24 31-24t31 24q0 18-8 26 4 26-23 26t-23-26q-8-8-8-26z" fill="url(#d2)"/><path d="M154 88q0-10 23-10t23 10q2 22-23 22t-23-22z" fill="#ffe9bd"/>
        <g class="geye"><circle cx="162" cy="60" r="8" fill="#fff"/><circle cx="163" cy="62" r="4" fill="#33200f"/></g><g class="geye"><circle cx="192" cy="60" r="8" fill="#fff"/><circle cx="191" cy="62" r="4" fill="#33200f"/></g><path class="lidg" d="M153 59q0-9 9-9t9 9zM183 59q0-9 9-9t9 9z" fill="#e79d27"/><circle cx="170" cy="86" r="2.5" fill="#7a4424"/><circle cx="184" cy="86" r="2.5" fill="#7a4424"/><path id="gmund" d="M167 101q10-8 20 0" stroke="#7a4424" stroke-width="3" fill="none" stroke-linecap="round"/>
        <g id="rosy" fill="#ff5f57" opacity=".75"><circle cx="152" cy="76" r="7"/><circle cx="202" cy="76" r="7"/></g>
        <g id="thermo"><path d="M186 100l48 14" stroke="#fff" stroke-width="9" stroke-linecap="round"/><path id="merc" d="M186 100l44 13" stroke="#ff3b30" stroke-width="4" stroke-linecap="round"/></g></g>
      <g id="wrap"><path d="M152 118q26 12 54 0v34q-26 12-50 0z" fill="#e11d48"/><path d="M152 130q27 12 54 0M154 143q26 11 52 0" stroke="#ffb4c2" stroke-width="4" fill="none"/><path id="wend" d="M200 144l20 6-4 40-20-4z" fill="#be123c"/></g></g>
    <path d="M104 212h152v15H104z" fill="#cfeee8"/><path d="M122 227v23M238 227v23" stroke="#2f7a70" stroke-width="8"/>
    ${many(12, i => `<circle class="germ" cx="214" cy="100" r="${3 + i % 4}" fill="#6fcf5b" opacity="0"/>`)}${many(9, i => `<g transform="translate(${100 + i * 20} ${150 - i % 3 * 26})"><path class="lieb" d="M0 6C-14-6-6-16 0-8 6-16 14-6 0 6z" fill="#fb3f6c" opacity="0"/></g>`)}`),
  idle() {
    gsap.to('#ghead', { rotation: -5, svgOrigin: '178 112', duration: 1.3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#giraffe', { scaleY: .98, svgOrigin: '178 222', duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#wend', { rotation: 7, svgOrigin: '208 146', duration: .9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#rosy', { opacity: .35, duration: .6, repeat: -1, yoyo: true });
    gsap.to('#cross', { scale: 1.08, transformOrigin: '50% 50%', duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win() {
    gsap.killTweensOf('#rosy, #ghead');
    return gsap.timeline().to('#merc', { attr: { d: 'M186 100l8 2.4' }, stroke: '#22c55e', duration: .7, ease: 'power2.inOut' }).to('#rosy', { opacity: 0, duration: .7 }, '<')
      .to('#thermo', { x: 130, y: -90, rotation: 400, transformOrigin: '50% 50%', opacity: 0, duration: .5, ease: 'power2.in' }).to('#gmund', { attr: { d: 'M163 97q14 17 28 0' }, duration: .15 }, '<').to('.lidg', { opacity: 0, duration: .1 }, '<').to('.geye', { scale: 1.2, transformOrigin: '50% 50%', duration: .3, ease: 'back.out(4)' }, '<')
      .to('#wrap', { x: -150, y: 90, rotation: -120, transformOrigin: '50% 50%', opacity: 0, duration: .6, ease: 'power2.in' }, '<')
      .to('#ghead', { rotation: 10, svgOrigin: '178 112', duration: .2, repeat: 5, yoyo: true, ease: 'sine.inOut' }).fromTo('.lieb', { opacity: 1, y: 30, scale: .2, transformOrigin: '50% 50%' }, { y: -70, scale: 1.8, opacity: 0, duration: 1, stagger: .05, ease: 'power1.out' }, '<');
  },
  fail: () => gsap.timeline().to('#giraffe', { y: 6, duration: .3 }).to('#giraffe', { y: -5, duration: .08 }).fromTo('.germ', { opacity: 1, x: 0, y: 0 }, { x: () => rnd(40, 140), y: () => rnd(-60, 70), opacity: 0, duration: .7, ease: 'power3.out' }, '<').to('#giraffe', { x: 4, duration: .05, repeat: 7, yoyo: true }, '<').to('#giraffe', { x: 0, y: 0, duration: .2 })
};

// Busy octopus in the office
const office = {
  art: svg(`<defs><linearGradient id="o1" x2="0" y2="1"><stop stop-color="#29306e"/><stop offset="1" stop-color="#5a4fa8"/></linearGradient><linearGradient id="o2" x2="0" y2="1"><stop stop-color="#ff8bb8"/><stop offset="1" stop-color="#d9387a"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#o1)"/><rect x="24" y="22" width="94" height="84" rx="6" fill="#8fd0ff"/>${many(5, i => `<rect x="${29 + i * 17}" y="${106 - [34, 52, 28, 60, 40][i]}" width="15" height="${[34, 52, 28, 60, 40][i]}" fill="#4470b8"/>`)}<path d="M71 22v84M24 64h94" stroke="#e8ecff" stroke-width="4"/><rect x="24" y="22" width="94" height="84" rx="6" fill="none" stroke="#e8ecff" stroke-width="6"/>
    <circle cx="300" cy="52" r="25" fill="#fff" stroke="#f59e0b" stroke-width="6"/><path d="M300 52l9 7" stroke="#29306e" stroke-width="4" stroke-linecap="round"/><path id="um" d="M300 52v-17" stroke="#e11d48" stroke-width="3" stroke-linecap="round"/>
    <g id="krake"><path id="kbody" d="M128 170q-10-92 52-92t52 92z" fill="url(#o2)"/><circle cx="146" cy="108" r="5" fill="#ffb3d1"/><circle cx="156" cy="96" r="3.5" fill="#ffb3d1"/><circle cx="216" cy="112" r="4" fill="#ffb3d1"/>
      <circle cx="164" cy="126" r="12" fill="#fff"/><circle class="kpup" cx="165" cy="129" r="5.5" fill="#2a1030"/><circle cx="198" cy="126" r="12" fill="#fff"/><circle class="kpup" cx="199" cy="129" r="5.5" fill="#2a1030"/><path d="M152 126h-10M210 126h10M177 126h8" stroke="#20254f" stroke-width="3"/><circle cx="164" cy="126" r="13" fill="none" stroke="#20254f" stroke-width="3"/><circle cx="198" cy="126" r="13" fill="none" stroke="#20254f" stroke-width="3"/>
      <path id="kmund" d="M173 148q8-4 16 0" stroke="#7a1545" stroke-width="3.5" fill="none" stroke-linecap="round"/></g>
    <path d="M0 196h360v64H0z" fill="#8a4f33"/><path d="M0 196h360v7H0z" fill="#c57f55"/>
    <g id="stapel">${many(7, i => `<rect x="${42 + (i * 5 % 9)}" y="${188 - i * 8}" width="56" height="7" rx="1.5" fill="${['#fff', '#dbe4ff', '#fff3c9'][i % 3]}" stroke="#a9b2d6"/>`)}</g>
    <g stroke="#d9387a" stroke-width="13" stroke-linecap="round" fill="none"><path class="tent" d="M134 162q-26-10-24 24"/><path class="tent" d="M146 166q-16 4-12 28"/><path class="tent" d="M218 166q14 8 12 28"/><path id="starm" d="M226 158q26-18 40-22"/></g>
    <g id="laptop"><rect x="146" y="164" width="70" height="36" rx="4" fill="#2c3566"/><circle cx="181" cy="182" r="6" fill="#7dd3fc"/><path d="M136 198h90l6 8H130z" fill="#c9d2ea"/></g>
    <g id="doc"><rect x="238" y="188" width="72" height="12" rx="2" fill="#fff"/><path d="M246 194h40" stroke="#a9b2d6" stroke-width="2"/></g><g id="okay" opacity="0"><rect x="222" y="78" width="106" height="44" rx="9" fill="#173d45" stroke="#34d399" stroke-width="6"/><text x="275" y="111" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="30" fill="#34d399">OK!</text></g>
    <g id="stempel"><path d="M261 142h18v18h-18z" fill="#7a3f25"/><circle cx="270" cy="138" r="11" fill="#a5623f"/><path d="M251 158h38v10h-38z" fill="#e11d48"/></g>
    ${many(16, i => `<rect class="blatt" x="62" y="140" width="24" height="31" rx="2" fill="${['#fff', '#dbe4ff', '#fff3c9'][i % 3]}" stroke="#a9b2d6" opacity="0"/>`)}`),
  idle() {
    gsap.to('.tent', { y: -7, duration: .16, stagger: { each: .07, repeat: -1, yoyo: true } });
    gsap.to('#um', { rotation: 360, svgOrigin: '300 52', duration: 3, repeat: -1, ease: 'none' });
    gsap.to('.kpup', { x: -4, duration: .25, repeat: -1, yoyo: true, repeatDelay: .7 });
    gsap.to('#stapel', { skewX: 4, svgOrigin: '70 196', duration: .8, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#kbody', { scaleX: 1.03, transformOrigin: '50% 100%', duration: .6, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win: () => gsap.timeline().to('#stempel, #starm', { y: -30, duration: .25, ease: 'power2.out' }).to('#stempel, #starm', { y: 21, duration: .1, ease: 'power3.in' })
    .to('#doc, #laptop', { y: -9, duration: .07, repeat: 1, yoyo: true }).fromTo('#okay', { opacity: 1, scale: 3, rotation: 14, transformOrigin: '50% 50%' }, { scale: 1, rotation: -8, duration: .35, ease: 'back.out(2)' }, '<')
    .to('#stempel, #starm', { y: 10, duration: .3 }, '<').to('#kmund', { attr: { d: 'M167 145q14 17 28 0' }, duration: .15 }, '<').set('#stapel', { opacity: 0 }, '<')
    .fromTo('.blatt', { opacity: 1, x: 0, y: 0 }, { x: () => rnd(-50, 250), y: () => rnd(-150, -50), rotation: () => rnd(-220, 220), duration: .7, stagger: .015, ease: 'power3.out' }, '<').to('.blatt', { y: 130, x: '+=20', rotation: '+=140', duration: 1, ease: 'sine.in' })
    .to('#krake', { y: -22, duration: .2, repeat: 3, yoyo: true, ease: 'power1.out' }, '<-.5'),
  fail: () => gsap.timeline().to('#stapel', { rotation: -24, svgOrigin: '42 196', duration: .35, ease: 'power2.in' }).to('#krake', { x: -10, duration: .25 }, '<').to('#krake', { y: 4, duration: .05, repeat: 7, yoyo: true }).to('#stapel', { rotation: 0, svgOrigin: '42 196', duration: .6, ease: 'bounce.out' }).to('#krake', { x: 0, y: 0, duration: .25 }, '<')
};

// Little plane drawing a heart
const airport = {
  art: svg(`<defs><linearGradient id="y1" x2="0" y2="1"><stop stop-color="#2563d9"/><stop offset=".6" stop-color="#7cc4ff"/><stop offset="1" stop-color="#ffe0c2"/></linearGradient><linearGradient id="y2" x2="0" y2="1"><stop stop-color="#ff7a59"/><stop offset="1" stop-color="#d92d3a"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#y1)"/><circle cx="300" cy="50" r="24" fill="#fff2b3"/>
    <g opacity=".55">${[[40, 70, 1], [230, 46, .8], [380, 96, 1.1]].map(([x, y, s]) => `<g transform="translate(${x} ${y}) scale(${s})" fill="#fff"><g class="farc"><circle cx="-20" cy="4" r="12"/><circle r="17"/><circle cx="20" cy="4" r="12"/><rect x="-32" y="2" width="64" height="14" rx="7"/></g></g>`).join('')}</g>
    <path d="M0 236l60-40 50 30 70-46 66 44 48-26 66 36v26H0z" fill="#5f8f7a" opacity=".5"/>
    <path id="trail" d="M180 176C110 130 96 96 118 70 142 46 172 60 180 88 188 60 218 46 242 70 264 96 250 130 180 176" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0"/>
    <g id="flieger"><g id="fbob"><path d="M96 118l-26-30h20l26 26z" fill="#f8c33b"/><path d="M86 128q-4-26 40-28h76q50 0 56 28 0 24-52 26h-70q-40 0-50-26z" fill="url(#y2)"/><path d="M96 140q60 14 156-4-12 18-46 18h-70q-28 0-40-14z" fill="#fff" opacity=".85"/>
      <path d="M162 101q4-24 26-24t28 24z" fill="#c9efff" stroke="#fff" stroke-width="4"/><circle cx="188" cy="92" r="11" fill="#b9784a"/><circle cx="178" cy="85" r="4.5" fill="#8a5230"/><circle cx="198" cy="85" r="4.5" fill="#8a5230"/><path d="M178 90h20" stroke="#3a2416" stroke-width="5"/><circle cx="183" cy="90" r="3.5" fill="#aee6ff"/><circle cx="194" cy="90" r="3.5" fill="#aee6ff"/><path id="schal" d="M180 100q-18 2-34-6l2 10q16 6 32 4z" fill="#facc15"/>
      <circle cx="232" cy="120" r="6.5" fill="#fff"/><circle cx="234" cy="120" r="3" fill="#222"/><path id="fmund" d="M228 138q8 5 16 0" stroke="#7a1520" stroke-width="3.5" fill="none" stroke-linecap="round"/><path d="M140 130h58l-22 28h-50z" fill="#f8c33b"/><ellipse id="prop" cx="264" cy="126" rx="5" ry="32" fill="#fff" opacity=".75"/><circle cx="262" cy="126" r="6" fill="#3a2f4f"/></g></g>
    ${[[60, 226, 1.2], [190, 240, 1.5], [320, 222, 1.2]].map(([x, y, s]) => `<g transform="translate(${x} ${y}) scale(${s})" fill="#fff"><g class="nearc"><circle cx="-34" cy="6" r="20"/><circle r="28"/><circle cx="34" cy="6" r="20"/><rect x="-54" y="4" width="108" height="30" rx="14"/></g></g>`).join('')}
    <g id="gewitter" opacity="0"><g fill="#46506e"><circle cx="250" cy="62" r="24"/><circle cx="284" cy="50" r="30"/><circle cx="316" cy="64" r="22"/><rect x="230" y="60" width="106" height="26" rx="13"/></g><path id="yblitz" d="M286 84l-16 28h12l-8 26 26-36h-13l10-18z" fill="#ffe45c"/></g>`),
  idle() {
    gsap.to('#fbob', { y: 9, rotation: 3, svgOrigin: '170 126', duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('#prop', { scaleY: 1 }, { scaleY: .15, svgOrigin: '264 126', duration: .05, repeat: -1, yoyo: true });
    gsap.to('#schal', { skewY: 12, transformOrigin: '100% 50%', duration: .2, repeat: -1, yoyo: true });
    gsap.fromTo('.nearc', { x: 40 }, { x: -40, duration: 3.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('.farc', { x: 20 }, { x: -50, duration: 5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win() {
    const trail = document.querySelector('#scene #trail');
    const length = trail.getTotalLength();
    const at = { p: 0 };
    // The plane is drawn around (170, 126); follow() keeps its nose on the heart line.
    const follow = () => {
      const a = trail.getPointAtLength(Math.max(0, at.p * length - 2));
      const b = trail.getPointAtLength(Math.min(length, at.p * length + 2));
      trail.style.strokeDashoffset = length * (1 - at.p);
      gsap.set('#flieger', { x: b.x - 170, y: b.y - 126, rotation: Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI });
    };
    return gsap.timeline().set(trail, { strokeDasharray: length, strokeDashoffset: length }).to('#flieger', { scale: .34, x: 10, y: 50, transformOrigin: '50% 50%', duration: .4, ease: 'power2.inOut' }).set(trail, { opacity: .95 })
      .to(at, { p: 1, duration: 1.5, ease: 'sine.inOut', onUpdate: follow })
      .to(trail, { stroke: '#ff5c8a', strokeWidth: 14, duration: .3 }).to(trail, { scale: 1.08, svgOrigin: '180 110', duration: .2, repeat: 3, yoyo: true, ease: 'sine.inOut' }, '<')
      .to('#fmund', { attr: { d: 'M224 135q12 15 24 0' }, duration: .1 }, '<').fromTo('#flieger', { x: -330, y: 0, scale: .6, rotation: -8 }, { x: 10, y: -8, rotation: 0, duration: .8, ease: 'power2.out', immediateRender: false }, '<');
  },
  fail: () => gsap.timeline().fromTo('#gewitter', { opacity: 0, x: 80 }, { opacity: 1, x: 0, duration: .3 }).to('#yblitz', { opacity: 0, duration: .06, repeat: 5, yoyo: true }).to('#flieger', { y: 34, rotation: 14, transformOrigin: '50% 50%', duration: .25 }, '<').to('#flieger', { x: 6, duration: .05, repeat: 9, yoyo: true }).to('#flieger', { x: 0, y: 0, rotation: 0, duration: .5, ease: 'back.out(2)' }).to('#gewitter', { opacity: 0, x: 80, duration: .3 }, '<')
};

// Flamingo trying on hats
const shop = {
  art: svg(`<defs><linearGradient id="sh1" x2="0" y2="1"><stop stop-color="#5b2a86"/><stop offset="1" stop-color="#e0669b"/></linearGradient><linearGradient id="sh2" x2="1" y2="1"><stop stop-color="#e9fbff"/><stop offset=".5" stop-color="#a9dcf5"/><stop offset="1" stop-color="#d8f3ff"/></linearGradient><linearGradient id="sh3" x2="0" y2="1"><stop stop-color="#ffb0c8"/><stop offset="1" stop-color="#ff5d94"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#sh1)"/>${many(9, i => `<path d="M${i * 40} 0h40v12q0 16-20 16t-20-16z" fill="${i % 2 ? '#fff' : '#facc15'}"/>`)}<path d="M0 214h360v46H0z" fill="#4a1d57"/><path d="M0 214h360v5H0z" fill="#ffc36b"/>
    <path d="M18 82h92M18 138h92" stroke="#ffd79a" stroke-width="7" stroke-linecap="round"/><path d="M26 78h34l-4-5q-2-16-13-16t-13 16z" fill="#34d399"/><path d="M74 78q2-22 16-22t16 22z" fill="#38bdf8"/><circle cx="90" cy="55" r="5" fill="#fff"/><rect x="30" y="106" width="28" height="28" rx="4" fill="#fb923c"/><path d="M36 106q8-14 16 0" stroke="#fff" stroke-width="3" fill="none"/><path d="M72 134l6-20 12 8 10-12 8 24z" fill="#facc15"/>
    <ellipse cx="292" cy="218" rx="44" ry="6" fill="#26092e" opacity=".6"/><path d="M292 70v146" stroke="#b7791f" stroke-width="8"/><ellipse cx="292" cy="126" rx="40" ry="74" fill="#ffcf6b"/><ellipse cx="292" cy="126" rx="33" ry="66" fill="url(#sh2)"/><path id="glanz" d="M270 104l28-38M272 128l42-58" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".8"/>
    <g id="flamingo"><ellipse cx="180" cy="222" rx="34" ry="5" fill="#26092e" opacity=".6"/><path d="M176 176v44h12" stroke="#e8437d" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path id="bein" d="M190 176l14 18-16 6" stroke="#e8437d" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M130 158q10-34 54-30 34 4 30 30-6 26-40 26-30 0-44-26z" fill="url(#sh3)"/><path d="M130 158q-14-2-18-14 22-6 34 6z" fill="#ff86ad"/><path id="fluegel" d="M150 154q22-18 46 0-16 22-46 0z" fill="#e8437d"/>
      <g id="hals"><path d="M204 150q24-22 6-44t-4-34" stroke="#ff7ba6" stroke-width="13" fill="none" stroke-linecap="round"/><circle cx="208" cy="70" r="16" fill="#ff9dbd"/><path d="M220 64q22 2 18 20-4 4-7-2-2-6-14-6z" fill="#ffe9c9"/><path d="M234 74q6 4 4 10-4 4-7-2z" fill="#222"/><circle class="heye" cx="212" cy="67" r="4" fill="#33122b"/>
        <g id="topf" opacity="0"><path d="M188 60h40v-20q0-6-6-6h-28q-6 0-6 6z" fill="#8b95a5"/><path d="M228 44h16M172 44h16" stroke="#5d6675" stroke-width="6" stroke-linecap="round"/><path d="M184 60h48" stroke="#5d6675" stroke-width="5" stroke-linecap="round"/></g>
        <g id="hut" opacity="0"><ellipse cx="206" cy="58" rx="34" ry="7" fill="#facc15" transform="rotate(-8 206 58)"/><path d="M186 57q0-28 20-28t20 24q-20 8-40 4z" fill="#ffdf57"/><path d="M186 52q20 5 40-4v7q-20 7-40 4z" fill="#7c3aed"/><circle cx="226" cy="50" r="7" fill="#fb3f6c"/></g></g></g>
    <g id="preis"><path d="M148 160l-8 12" stroke="#fff" stroke-width="2"/><path d="M116 170h40v20h-40z" fill="#fff"/><text x="136" y="185" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="13" fill="#e11d48">-50%</text></g>
    ${many(12, i => `<g transform="translate(${i % 2 ? 292 + 42 * Math.cos(i) : 206 + 56 * Math.cos(i)} ${i % 2 ? 126 + 70 * Math.sin(i) : 72 + 40 * Math.sin(i)})"><path class="funkel" d="M0-10l2.8 7.2L10 0 2.8 2.8 0 10l-2.8-7.2L-10 0l7.2-2.8z" fill="#fff6bf" opacity="0"/></g>`)}`),
  idle() {
    gsap.to('#hals', { rotation: 5, svgOrigin: '204 150', duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#bein', { rotation: 10, svgOrigin: '190 176', duration: .9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#glanz', { opacity: .2, x: 6, duration: 1, repeat: -1, yoyo: true });
    gsap.to('#preis', { rotation: 12, svgOrigin: '148 160', duration: .7, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.heye', { keyframes: { scaleY: [1, .1, 1] }, transformOrigin: '50% 50%', duration: .18, repeat: -1, repeatDelay: 1.7 });
  },
  win: () => gsap.timeline().fromTo('#hut', { opacity: 1, y: -110, rotation: 300, transformOrigin: '50% 50%' }, { y: 0, rotation: 0, duration: .7, ease: 'bounce.out' }).to('#preis', { y: 120, opacity: 0, duration: .5, ease: 'power2.in' }, .2)
    .to('#flamingo', { scaleX: -1, svgOrigin: '180 220', duration: .2, repeat: 3, yoyo: true, ease: 'sine.inOut' }, .75).to('#flamingo', { y: -16, duration: .2, repeat: 3, yoyo: true, ease: 'power1.out' }, '<').to('#fluegel', { rotation: -50, svgOrigin: '194 154', duration: .14, repeat: 5, yoyo: true }, '<')
    .fromTo('.funkel', { opacity: 1, scale: 0, transformOrigin: '50% 50%' }, { scale: 1.9, opacity: 0, rotation: 120, duration: .8, stagger: .06 }, '<'),
  fail: () => gsap.timeline().fromTo('#topf', { opacity: 1, y: -90 }, { y: 14, duration: .4, ease: 'bounce.out' }).to('#flamingo', { x: 5, duration: .06, repeat: 9, yoyo: true }).to('#topf', { y: -110, rotation: 90, transformOrigin: '50% 50%', duration: .35, ease: 'power2.in' }).set('#topf', { opacity: 0, rotation: 0 })
};

// Owl at the blackboard
const school = {
  art: svg(`<defs><linearGradient id="z1" x2="0" y2="1"><stop stop-color="#f4d58d"/><stop offset="1" stop-color="#e0a458"/></linearGradient><linearGradient id="z2" x2="0" y2="1"><stop stop-color="#22664f"/><stop offset="1" stop-color="#12402f"/></linearGradient><linearGradient id="z3" x2="0" y2="1"><stop stop-color="#a06c48"/><stop offset="1" stop-color="#6b4226"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#z1)"/><rect x="22" y="20" width="212" height="136" rx="6" fill="#8a5237"/><rect x="31" y="29" width="194" height="118" fill="url(#z2)"/>
    <g fill="none" stroke="#e9fff5" stroke-linecap="round" stroke-width="3" opacity=".75"><path d="M46 50h22M46 60h14M196 42l12 20h-24z"/><circle cx="200" cy="124" r="11"/><path d="M42 128q8-12 16 0t16 0"/></g>
    <path class="kreide" d="M84 116L108 50 132 116M93 94h30" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" opacity="0"/><path class="kreide" d="M146 80h30M161 65v30" fill="none" stroke="#facc15" stroke-width="8" stroke-linecap="round" opacity="0"/><path class="kreide" d="M82 132q46 10 96-2" fill="none" stroke="#ff8fa3" stroke-width="5" stroke-linecap="round" opacity="0"/>
    <path d="M0 208h360v52H0z" fill="#9a5a33"/><path d="M0 208h360v6H0z" fill="#c98556"/>
    <rect x="34" y="194" width="76" height="14" rx="3" fill="#e11d48"/><rect x="40" y="181" width="66" height="13" rx="3" fill="#2563eb"/><rect x="34" y="169" width="70" height="12" rx="3" fill="#10b981"/><g id="apfel"><circle cx="66" cy="157" r="12" fill="#ef4444"/><circle cx="75" cy="157" r="11" fill="#ef4444"/><path d="M70 148q0-8 5-10" stroke="#6b4226" stroke-width="3" fill="none"/><path d="M74 142q10-8 14 0-8 6-14 0z" fill="#34a853"/></g>
    <g id="eule"><path d="M232 210q-8-104 46-104t46 104z" fill="url(#z3)"/><path d="M250 210q-4-58 28-58t28 58z" fill="#f2dcb8"/>${many(9, i => `<path d="M${258 + i % 3 * 14} ${172 + (i / 3 | 0) * 12}q6 7 12 0" stroke="#b98a5c" stroke-width="3" fill="none" stroke-linecap="round"/>`)}<path d="M262 208v7M270 208v7M286 208v7M294 208v7" stroke="#f59e0b" stroke-width="5" stroke-linecap="round"/><path id="flr" d="M316 150q18 22 4 50-14-12-12-44z" fill="#5a3620"/>
      <g id="fll"><path d="M242 152q-24 6-36-16 26-12 42-2z" fill="#5a3620"/><path d="M210 136L194 116" stroke="#fff" stroke-width="5" stroke-linecap="round"/></g>
      <g id="ekopf"><path d="M236 116l-2-26 22 12zM320 116l2-26-22 12z" fill="#6b4226"/><ellipse cx="278" cy="122" rx="42" ry="32" fill="#a06c48"/><circle cx="260" cy="122" r="18" fill="#fff"/><circle cx="296" cy="122" r="18" fill="#fff"/><circle class="epup" cx="260" cy="122" r="8" fill="#22150c"/><circle class="epup" cx="296" cy="122" r="8" fill="#22150c"/><circle cx="260" cy="122" r="18" fill="none" stroke="#d4a017" stroke-width="4"/><circle cx="296" cy="122" r="18" fill="none" stroke="#d4a017" stroke-width="4"/><path d="M272 132h12l-6 12z" fill="#f59e0b"/>
        <g id="mba"><path d="M254 92v12q24 8 48 0V92z" fill="#2d3566"/><path d="M278 70l50 18-50 18-50-18z" fill="#1f2547"/><path d="M278 88l38 6v18" stroke="#facc15" stroke-width="3" fill="none"/><circle cx="316" cy="114" r="4" fill="#facc15"/></g></g></g>
    <g fill="#fff">${many(9, i => `<circle class="kstaub" cx="${60 + i * 17}" cy="${66 + i % 3 * 22}" r="${10 + i % 3 * 5}" opacity="0"/>`)}</g>`),
  idle() {
    gsap.to('#fll', { rotation: 10, svgOrigin: '240 146', duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.epup', { x: -6, duration: .25, repeat: -1, yoyo: true, repeatDelay: 1 });
    gsap.to('#ekopf', { rotation: 5, svgOrigin: '278 140', duration: 1.2, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#apfel', { scaleY: .94, transformOrigin: '50% 100%', duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win() {
    const draw = gsap.timeline();
    $$('.kreide').forEach(line => {
      const length = line.getTotalLength();
      draw.set(line, { opacity: 1, strokeDasharray: length, strokeDashoffset: length }).to(line, { strokeDashoffset: 0, duration: .4, ease: 'power1.inOut' });
    });
    return gsap.timeline().to('#eule', { x: -14, duration: .2 }).add(draw, '<')
      .to('#mba', { y: -74, rotation: 360, transformOrigin: '50% 50%', duration: .45, ease: 'power2.out' }).to('#eule', { y: -20, duration: .2, repeat: 3, yoyo: true, ease: 'power1.out' }, '<').to('#flr', { rotation: -60, svgOrigin: '314 154', duration: .12, repeat: 7, yoyo: true }, '<').to('#apfel', { y: -30, rotation: 360, duration: .3, ease: 'power2.out' }, '<').to('#apfel', { y: 0, duration: .35, ease: 'bounce.out' }).to('#mba', { y: 0, duration: .5, ease: 'bounce.out' }, '<');
  },
  fail: () => gsap.timeline().fromTo('.kstaub', { opacity: .9, scale: .4, x: 0, transformOrigin: '50% 50%' }, { scale: 2, x: () => rnd(-30, 30), opacity: 0, duration: .8, stagger: .04 }).to('#eule', { rotation: 4, svgOrigin: '278 210', duration: .1, repeat: 5, yoyo: true }, '<').to('#eule', { rotation: 0, svgOrigin: '278 210', duration: .1 })
};

// Dog driver at a traffic light
const car = {
  art: svg(`<defs><linearGradient id="u1" x2="0" y2="1"><stop stop-color="#1c1147"/><stop offset="1" stop-color="#e0618a"/></linearGradient><linearGradient id="u2" x2="0" y2="1"><stop stop-color="#ffd23f"/><stop offset="1" stop-color="#f08c00"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#u1)"/><circle cx="92" cy="60" r="26" fill="#ffe6b0"/><g id="skyline">${many(18, i => { const h = [70, 104, 60, 122, 84, 96][i % 6]; return `<rect x="${i * 44}" y="${196 - h}" width="40" height="${h}" fill="#33205f"/>` + many(6, j => (i + j) % 3 ? `<rect x="${i * 44 + 6 + j % 2 * 17}" y="${206 - h + (j >> 1) * 18}" width="9" height="10" fill="#ffd36a" opacity="${.4 + j % 3 * .25}"/>` : ''); })}</g>
    <path d="M0 196h360v64H0z" fill="#2a2745"/><path d="M0 196h360v5H0z" fill="#8b86b8"/><g id="mitte">${many(15, i => `<path d="M${i * 60} 246h34" stroke="#fff" stroke-width="5" opacity=".8"/>`)}</g>
    <g id="ampel"><path d="M304 92v110" stroke="#191633" stroke-width="8"/><rect x="284" y="26" width="40" height="92" rx="12" fill="#191633"/><circle id="arot" cx="304" cy="46" r="11" fill="#ff3b30"/><circle id="agelb" cx="304" cy="72" r="11" fill="#5c4a12"/><circle id="agruen" cx="304" cy="98" r="11" fill="#12492c"/></g>
    <g id="wind">${many(6, i => `<path d="M30 ${120 + i * 16}h${40 + i % 3 * 22}" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity="0"/>`)}</g>
    <g id="auto"><ellipse cx="156" cy="232" rx="104" ry="7" fill="#0d0b20" opacity=".6"/><g id="karosse"><path d="M96 164q10-56 44-56h40q32 0 48 56z" fill="#ffe8a3"/><path d="M108 162q8-44 34-44h8v44zM158 118h22q22 0 34 44h-56z" fill="#9fdcff"/>
        <g id="hund"><circle cx="182" cy="144" r="18" fill="#c98a4b"/><ellipse cx="194" cy="150" rx="11" ry="8" fill="#f3d9b1"/><circle cx="203" cy="147" r="4" fill="#2b1a12"/><circle cx="186" cy="139" r="3" fill="#2b1a12"/><path id="ohr" d="M172 130q-24 0-28 18 18 6 30-6z" fill="#7a4a24"/><path id="zunge" d="M192 156q2 10 8 8 4-4 0-10z" fill="#ff6b81"/></g>
        <path d="M50 190v-18q2-14 18-14h150q34 4 40 28v14q0 8-8 8H58q-8 0-8-8z" fill="url(#u2)"/><path d="M154 160v46" stroke="#c96f00" stroke-width="3"/><path d="M164 176h14" stroke="#c96f00" stroke-width="5" stroke-linecap="round"/><circle cx="248" cy="182" r="8" fill="#fffbe0"/><path d="M254 182l90-20v48z" fill="#fff6c9" opacity=".25"/><path d="M46 202h216v9H46z" fill="#5b5f7a"/><rect x="50" y="174" width="9" height="13" rx="3" fill="#e11d48"/></g>
      ${[98, 212].map(x => `<circle cx="${x}" cy="212" r="22" fill="#14122b"/><g class="rad"><circle cx="${x}" cy="212" r="11" fill="#c9cfe6"/><path d="M${x - 9} 212h18M${x} 203v18" stroke="#6b7192" stroke-width="3.5"/></g>`).join('')}</g>
    <g id="hup" opacity="0"><path d="M240 72l12 14 18-6-4 18 18 8-18 8 4 18-18-6-12 14-12-14-18 6 4-18-18-8 18-8-4-18 18 6z" fill="#facc15"/><text x="240" y="111" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="13" fill="#7a1520">TUUT</text></g>
    ${many(8, i => `<circle class="abgas" cx="42" cy="206" r="${6 + i % 3 * 3}" fill="#d9d3ee" opacity="0"/>`)}`),
  idle() {
    gsap.to('#karosse', { y: -2, duration: .1, repeat: -1, yoyo: true });
    gsap.to('#zunge', { scaleY: 1.5, transformOrigin: '50% 0%', duration: .16, repeat: -1, yoyo: true });
    gsap.to('#hund', { rotation: 5, svgOrigin: '182 162', duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.fromTo('.abgas', { x: 0, y: 0, scale: .4, opacity: .6, transformOrigin: '50% 50%' }, { x: -46, y: -18, scale: 1.5, opacity: 0, duration: 1.2, stagger: { each: .15, repeat: -1 } });
    gsap.to('#arot', { opacity: .7, duration: .6, repeat: -1, yoyo: true });
  },
  win: () => gsap.timeline().set('#agelb', { attr: { fill: '#ffc93c' } }, .05).set('#agelb', { attr: { fill: '#5c4a12' } }, .4).set('#arot', { attr: { fill: '#4d1512' } }, .4).set('#agruen', { attr: { fill: '#2ee56b' } }, .4)
    .to('#auto', { rotation: -6, svgOrigin: '98 234', duration: .2, ease: 'power2.out' }, .5).to('.rad', { rotation: 1800, transformOrigin: '50% 50%', duration: 2, ease: 'power1.in' }, '<').to('#auto', { rotation: 0, svgOrigin: '98 234', x: 34, duration: .5, ease: 'power2.out' }, '>-1.8')
    .to('#mitte', { x: -480, duration: 1.7, ease: 'power1.in' }, .6).to('#skyline', { x: -300, duration: 1.7, ease: 'power1.in' }, .6).to('#ampel', { x: -420, duration: 1.1, ease: 'power1.in' }, .6).to('#ohr', { rotation: 30, svgOrigin: '172 134', duration: .09, repeat: 17, yoyo: true }, .7).fromTo('#wind path', { x: 340, opacity: .8 }, { x: -160, opacity: 0, duration: .5, stagger: { each: .08, repeat: 1 }, ease: 'none' }, 1),
  fail: () => gsap.timeline().to('#arot', { scale: 1.5, transformOrigin: '50% 50%', duration: .12, repeat: 5, yoyo: true }).to('#auto', { x: 14, duration: .12 }, '<').to('#auto', { x: 0, duration: .4, ease: 'elastic.out(1,.4)' }).fromTo('#hup', { opacity: 1, scale: 0, transformOrigin: '50% 50%' }, { scale: 1.1, duration: .25, ease: 'back.out(3)' }, '<').to('#hup', { opacity: 0, duration: .3 }, '+=.2')
};

// House lifted by balloons
const BALLOONS = [[128, 66, '#f43f5e'], [160, 44, '#facc15'], [196, 40, '#38bdf8'], [230, 62, '#34d399'], [146, 92, '#a78bfa'], [180, 76, '#fb923c'], [212, 92, '#f472b6']];
const house = {
  art: svg(`<defs><linearGradient id="w1" x2="0" y2="1"><stop stop-color="#4cc3ff"/><stop offset="1" stop-color="#e6fbff"/></linearGradient><linearGradient id="w2" x2="0" y2="1"><stop stop-color="#7ed957"/><stop offset="1" stop-color="#2f9e44"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#w1)"/>${[[56, 48, 1], [306, 74, .8]].map(([x, y, s]) => `<g transform="translate(${x} ${y}) scale(${s})" fill="#fff" opacity=".9"><g class="wolke"><circle cx="-20" cy="4" r="13"/><circle r="19"/><circle cx="22" cy="5" r="13"/><rect x="-33" y="4" width="68" height="14" rx="7"/></g></g>`).join('')}
    <path d="M0 196q80-40 170-18t190-14v96H0z" fill="#a5e27c"/><path d="M0 220q100-22 200-8t160-4v52H0z" fill="url(#w2)"/>
    ${[[46, 206, 1], [318, 204, 1.2]].map(([x, y, s]) => `<g transform="translate(${x} ${y}) scale(${s})"><path d="M0 14v-24" stroke="#7a4a24" stroke-width="7"/><circle cy="-26" r="20" fill="#2f9e44"/><circle cx="-12" cy="-16" r="12" fill="#37b24d"/><circle cx="12" cy="-18" r="13" fill="#40c057"/></g>`).join('')}
    <ellipse id="hgrund" cx="180" cy="232" rx="62" ry="8" fill="#1d6b2c" opacity=".55"/>
    <g id="haus"><g stroke="#fff" stroke-width="1.5">${BALLOONS.map(([x, y]) => `<path class="schnur" d="M${x} ${y + 18}L180 128"/>`).join('')}</g><g id="ballons">${BALLOONS.map(([x, y, c]) => `<g class="ballon"><ellipse cx="${x}" cy="${y}" rx="17" ry="20" fill="${c}"/><path d="M${x - 4} ${y + 24}h8l-4-6z" fill="${c}"/><path d="M${x - 8} ${y - 8}q3-7 9-7" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" opacity=".8"/></g>`).join('')}</g>
      <g id="hbau"><path d="M206 136v-16h16v32z" fill="#a5483b"/><path d="M130 168h100v62H130z" fill="#fff1d6"/><path d="M112 172l68-50 68 50z" fill="#e2554f"/><path d="M112 172l68-50 68 50h-15l-53-38-53 38z" fill="#b93a3f"/>
        <rect class="fenster" x="138" y="180" width="24" height="24" rx="3" fill="#5d7fa8"/><rect class="fenster" x="198" y="180" width="24" height="24" rx="3" fill="#5d7fa8"/><path d="M150 180v24M138 192h24M210 180v24M198 192h24" stroke="#fff" stroke-width="3"/><circle class="fenster" cx="180" cy="154" r="9" fill="#5d7fa8"/><path d="M168 230v-28q0-10 12-10t12 10v28z" fill="#8a4f33"/><circle cx="187" cy="213" r="2" fill="#facc15"/><path d="M136 206h28v6h-28zM196 206h28v6h-28z" fill="#8a4f33"/>${many(8, i => `<circle cx="${i < 4 ? 140 + i * 7 : 172 + i * 7}" cy="205" r="4" fill="${i % 2 ? '#f472b6' : '#facc15'}"/>`)}</g></g>
    <path id="peng" d="M128 36l8 18 18-8-8 18 18 8-18 8 8 18-18-8-8 18-8-18-18 8 8-18-18-8 18-8-8-18 18 8z" fill="#fff" opacity="0"/>
    ${many(10, i => `<circle class="erde" cx="${136 + i * 10}" cy="230" r="${3 + i % 3 * 2}" fill="#8a5a33" opacity="0"/>`)}`),
  idle() {
    gsap.to('.ballon', { y: -5, x: () => rnd(-4, 4), duration: () => rnd(.8, 1.5), repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#hbau', { scaleY: 1.03, transformOrigin: '50% 100%', duration: .9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.wolke', { x: 24, duration: 5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win: () => gsap.timeline().to('.fenster', { attr: { fill: '#ffe066' }, duration: .1, stagger: .12 }).to('#ballons', { scale: 1.12, svgOrigin: '180 110', duration: .5, ease: 'back.out(3)' }, '<').to('#haus', { x: 3, duration: .05, repeat: 7, yoyo: true })
    .fromTo('.erde', { opacity: 1, x: 0, y: 0 }, { x: i => (i - 4.5) * 14, y: () => rnd(-40, -10), duration: .3, ease: 'power2.out' }).to('.erde', { y: 30, opacity: 0, duration: .4, ease: 'power2.in' }).to('#haus', { y: -24, duration: 1.3, ease: 'power2.inOut' }, '<-.3').to('#hgrund', { scale: .5, opacity: .4, svgOrigin: '180 232', duration: 1.3 }, '<').to('#haus', { rotation: 5, svgOrigin: '180 80', duration: .4, repeat: 3, yoyo: true, ease: 'sine.inOut' }, '<.2'),
  fail: () => gsap.timeline().set('.ballon:first-child, .schnur:first-child', { opacity: 0 }).fromTo('#peng', { opacity: 1, scale: .3, transformOrigin: '50% 50%' }, { scale: 1.3, opacity: 0, duration: .35 }).to('#haus', { rotation: 3, svgOrigin: '230 230', duration: .12, repeat: 5, yoyo: true }, '<').to('#haus', { rotation: 0, svgOrigin: '230 230', duration: .1 }).fromTo('.ballon:first-child', { opacity: 1, scale: 0, transformOrigin: '50% 100%' }, { scale: 1, duration: .5, ease: 'back.out(2)', immediateRender: false }).to('.schnur:first-child', { opacity: 1, duration: .2 }, '<')
};

// Sunflower, watering can and a mole
const garden = {
  art: svg(`<defs><linearGradient id="j1" x2="0" y2="1"><stop stop-color="#59c9f5"/><stop offset="1" stop-color="#fdf6c9"/></linearGradient><linearGradient id="j2" x2="0" y2="1"><stop stop-color="#8a5230"/><stop offset="1" stop-color="#4f2b17"/></linearGradient><radialGradient id="j3"><stop stop-color="#8a4f1d"/><stop offset="1" stop-color="#5a2f10"/></radialGradient><clipPath id="jc"><path d="M50 100h110v106H50z"/></clipPath></defs>
    <rect width="360" height="260" fill="url(#j1)"/><path d="M0 170q90-44 190-14t170-12v80H0z" fill="#9ddc6a"/>${many(10, i => `<path d="M${i * 38 + 2} 196v-52l12-12 12 12v52z" fill="#fff" stroke="#cfd8dc" stroke-width="2"/>`)}<path d="M0 154h360v8H0zM0 178h360v8H0z" fill="#fff"/>
    <path d="M0 200h360v60H0z" fill="url(#j2)"/><path d="M0 194h360v14q-10 7-20 0t-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0-20 0z" fill="#4caf50"/>${many(14, i => `<circle cx="${i * 27 + 8}" cy="${222 + i * 13 % 30}" r="3" fill="#b07a4d" opacity=".6"/>`)}
    ${[[40, '#f472b6'], [66, '#a78bfa'], [322, '#fb7185']].map(([x, c]) => `<g class="blume"><path d="M${x} 202v-30" stroke="#2f9e44" stroke-width="4"/>${many(5, i => `<circle cx="${x + 8 * Math.cos(i * 1.257)}" cy="${168 + 8 * Math.sin(i * 1.257)}" r="6" fill="${c}"/>`)}<circle cx="${x}" cy="168" r="5" fill="#fff3bf"/></g>`).join('')}
    <path id="stiel" d="M180 206Q176 188 180 172" stroke="#2f9e44" stroke-width="9" fill="none" stroke-linecap="round"/><path class="jblatt" d="M180 198q-30-16-42 4 24 14 42-4z" fill="#40c057"/><path class="jblatt" d="M180 194q30-18 42 2-24 14-42-2z" fill="#37b24d"/>
    <g id="kopf"><g id="bluete">${many(14, i => `<ellipse cx="180" cy="130" rx="8.5" ry="19" fill="${i % 2 ? '#ffb703' : '#ffd43b'}" transform="rotate(${i * 25.714} 180 160)"/>`)}</g><circle cx="180" cy="160" r="22" fill="url(#j3)"/><path class="schlaf" d="M168 158q5 4 10 0M184 158q5 4 10 0" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round"/><g class="wach" opacity="0"><circle cx="173" cy="156" r="4.5" fill="#fff"/><circle cx="189" cy="156" r="4.5" fill="#fff"/><circle cx="174" cy="156" r="2" fill="#222"/><circle cx="190" cy="156" r="2" fill="#222"/></g><path id="jmund" d="M176 169q5 2 10 0" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round"/></g>
    <g id="kanne"><g id="kgiess"><path d="M278 92q34-4 30 34" stroke="#0e7490" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M252 96h44l6 52h-52z" fill="#22b8cf"/><path d="M254 132L224 98" stroke="#22b8cf" stroke-width="12" stroke-linecap="round"/><path d="M210 102l20-18 7 8-20 18z" fill="#0e7490"/><path d="M252 106h46" stroke="#99e9f2" stroke-width="5"/></g></g>
    ${many(16, i => `<path class="tropf" d="M${172 + i * 7 % 34} 108q6 9 0 13-6-4 0-13z" fill="#1c7ed6" opacity="0"/>`)}
    <g id="biene"><path class="bfl" d="M96 84q-4-20 10-18 8 8-2 20zM106 84q6-18 16-10 2 10-10 14z" fill="#fff" opacity=".85"/><ellipse cx="102" cy="92" rx="15" ry="10" fill="#fcc419"/><path d="M98 83v18M106 83v18" stroke="#33200f" stroke-width="4"/><circle cx="113" cy="90" r="2" fill="#222"/></g>
    <g clip-path="url(#jc)"><g id="maulwurf"><path d="M84 250v-58q0-24 24-24t24 24v58z" fill="#495057"/><circle cx="100" cy="186" r="7" fill="#fff" stroke="#111" stroke-width="3"/><circle cx="118" cy="186" r="7" fill="#fff" stroke="#111" stroke-width="3"/><circle cx="101" cy="187" r="2.5" fill="#111"/><circle cx="117" cy="187" r="2.5" fill="#111"/><ellipse cx="109" cy="197" rx="7" ry="5" fill="#ff8fa3"/></g></g>`),
  idle() {
    gsap.set('#bluete', { scale: .5, svgOrigin: '180 160' }); gsap.set('#maulwurf', { y: 60 });
    gsap.set('#kopf', { scale: .8, svgOrigin: '180 172' });
    gsap.to('#kopf', { rotation: 10, svgOrigin: '180 172', duration: 1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#kanne', { y: 7, duration: 1.1, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.bfl', { scaleY: .4, transformOrigin: '50% 100%', duration: .05, repeat: -1, yoyo: true });
    gsap.to('#biene', { keyframes: { x: [0, 30, 60, 20, 0], y: [0, -34, -10, 20, 0] }, duration: 4, repeat: -1, ease: 'none' });
    gsap.to('.blume', { rotation: 5, transformOrigin: '50% 100%', duration: 1, stagger: { each: .3, repeat: -1, yoyo: true }, ease: 'sine.inOut' });
  },
  win() {
    gsap.killTweensOf('#kopf');
    return gsap.timeline().to('#kgiess', { rotation: -30, svgOrigin: '276 122', duration: .35, ease: 'power2.inOut' }).to('#kopf', { rotation: 0, duration: .3 }, '<')
      .fromTo('.tropf', { opacity: 1, y: 14 }, { y: 84, opacity: .2, duration: .38, stagger: { each: .04, repeat: 1 }, ease: 'power1.in' }).set('.tropf', { opacity: 0 }).to('#kgiess', { rotation: 0, x: 24, svgOrigin: '276 122', duration: .4 }, '<')
      .to('#stiel', { attr: { d: 'M180 206Q172 160 180 124' }, duration: .9, ease: 'back.out(1.6)' }, '<-.2').to('#kopf', { y: -60, scale: 1.1, duration: .9, ease: 'back.out(1.6)' }, '<').to('.jblatt', { y: -18, scale: 1.2, transformOrigin: '50% 50%', duration: .9, ease: 'back.out(1.6)' }, '<')
      .to('#bluete', { scale: 1.1, rotation: 180, svgOrigin: '180 160', duration: .9, ease: 'elastic.out(1,.5)' }, '<.3').set('.schlaf', { opacity: 0 }, '<').set('.wach', { opacity: 1 }, '<').to('#jmund', { attr: { d: 'M172 167q9 12 18 0' }, duration: .15 }, '<');
  },
  fail: () => gsap.timeline().to('#maulwurf', { y: 0, duration: .35, ease: 'back.out(2)' }).to('#maulwurf', { rotation: 8, svgOrigin: '108 212', duration: .14, repeat: 5, yoyo: true }).to('#maulwurf', { y: 60, rotation: 0, duration: .3, ease: 'power2.in' })
};

// Surprise in the gift box
const party = {
  art: svg(`<defs><linearGradient id="x1" x2="0" y2="1"><stop stop-color="#2a0a4a"/><stop offset="1" stop-color="#7b1fa2"/></linearGradient><linearGradient id="x2" x2="1"><stop stop-color="#ff4d8d"/><stop offset="1" stop-color="#c2185b"/></linearGradient><radialGradient id="x3" cx=".35" cy=".3"><stop stop-color="#fff"/><stop offset="1" stop-color="#8e9bd6"/></radialGradient><clipPath id="xc"><path d="M40-60h280v216H40z"/></clipPath></defs>
    <rect width="360" height="260" fill="url(#x1)"/><g id="strahlen" opacity=".28">${many(8, i => `<path d="M180 36L${180 + 420 * Math.cos(i * .785 + .2)} ${36 + 420 * Math.sin(i * .785 + .2)}L${180 + 420 * Math.cos(i * .785 + .42)} ${36 + 420 * Math.sin(i * .785 + .42)}z" fill="${['#f472b6', '#38bdf8', '#facc15', '#34d399'][i % 4]}"/>`)}</g>
    <path d="M0 14q90 24 180 4t180-4" stroke="#fff" stroke-width="2.5" fill="none" opacity=".6"/>${many(11, i => `<path class="wimpel" d="M${12 + i * 32} ${[18, 22, 24, 24, 22, 17, 14, 12, 11, 11, 13][i]}h20l-10 20z" fill="${['#facc15', '#38bdf8', '#fb7185', '#34d399'][i % 4]}"/>`)}
    <path d="M180 0v18" stroke="#fff" stroke-width="3"/><g id="disco"><circle cx="180" cy="40" r="23" fill="url(#x3)"/><path d="M158 34h44M157 44h46M180 17v46M168 20q-7 20 0 40M192 20q7 20 0 40" stroke="#5f6bb0" stroke-width="1.5" fill="none"/></g>
    <path d="M0 214h360v46H0z" fill="#3c0f5e"/><path d="M0 214h360v5H0z" fill="#d17bff"/>
    <path d="M34 214v-32q0-8 8-8h48q8 0 8 8v32z" fill="#ffd9e8"/><path d="M34 184q8 12 16 0 8 12 16 0 8 12 16 0 8 12 16 0v-4q0-8-8-8H42q-8 0-8 8z" fill="#ff7eb0"/><path d="M50 172v-18M66 172v-18M82 172v-18" stroke="#fff" stroke-width="5"/>${[50, 66, 82].map(x => `<path class="kerze" d="M${x} 152q-6-7 0-15 6 8 0 15z" fill="#ffc53d"/>`).join('')}
    <g id="luftb"><path d="M300 140q-8 30 4 74" stroke="#fff" stroke-width="2" fill="none"/><ellipse cx="300" cy="112" rx="23" ry="28" fill="#38bdf8"/><path d="M288 98q4-10 12-11" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" opacity=".8"/></g>
    <g clip-path="url(#xc)"><g id="hase"><path d="M168 232l24-9-24-9 24-9-24-9 24-9-24-9 24-9-24-9" stroke="#cfd6ff" stroke-width="5" fill="none"/><g class="loeffel"><path d="M164 102q-20-48-4-52 14 2 16 50z" fill="#fff"/><path d="M165 92q-8-28-2-32 6 4 8 30z" fill="#ffb3cf"/></g><g class="loeffel"><path d="M196 102q20-48 4-52-14 2-16 50z" fill="#fff"/><path d="M195 92q8-28 2-32-6 4-8 30z" fill="#ffb3cf"/></g><circle cx="180" cy="122" r="31" fill="#fff"/><circle cx="168" cy="118" r="5" fill="#3a1650"/><circle cx="192" cy="118" r="5" fill="#3a1650"/><circle cx="158" cy="130" r="6" fill="#ffb3cf"/><circle cx="202" cy="130" r="6" fill="#ffb3cf"/><path d="M175 126h10l-5 5z" fill="#ff5c8a"/><path d="M168 133q12 14 24 0z" fill="#7a1545"/><path d="M176 133h8v6h-8z" fill="#fff"/></g></g>
    <g id="kiste"><path d="M128 152h104v66H128z" fill="url(#x2)"/><path d="M170 152h20v66h-20z" fill="#facc15"/><g id="deckel"><path d="M120 134h120v22H120z" fill="#ff6ba0"/><path d="M170 134h20v22h-20z" fill="#ffe066"/><path d="M180 134q-34-4-30-22 14-10 30 22zM180 134q34-4 30-22-14-10-30 22z" fill="#facc15"/></g></g>
    ${many(44, i => `<rect class="fetzen" x="178" y="146" width="${5 + i % 3 * 2}" height="${9 + i % 2 * 4}" rx="1" fill="${['#facc15', '#38bdf8', '#fb7185', '#34d399', '#fff'][i % 5]}" opacity="0"/>`)}`),
  idle() {
    gsap.set('#hase', { y: 130 });
    gsap.to('#strahlen', { rotation: 360, svgOrigin: '180 36', duration: 14, repeat: -1, ease: 'none' });
    gsap.to('#disco', { scaleX: .93, transformOrigin: '50% 50%', duration: .5, repeat: -1, yoyo: true });
    gsap.to('.wimpel', { rotation: 8, transformOrigin: '50% 0%', duration: .6, stagger: { each: .07, repeat: -1, yoyo: true }, ease: 'sine.inOut' });
    gsap.to('.kerze', { scaleY: 1.25, skewX: 8, transformOrigin: '50% 100%', duration: .16, stagger: { each: .06, repeat: -1, yoyo: true } });
    gsap.to('#luftb', { rotation: 6, svgOrigin: '304 214', duration: 1.3, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#deckel', { y: -5, duration: .09, repeat: -1, yoyo: true, repeatDelay: .5 });
  },
  win() {
    gsap.killTweensOf('#deckel');
    return gsap.timeline().to('#kiste', { scaleY: .84, scaleX: 1.08, svgOrigin: '180 218', duration: .2 }).to('#kiste', { scaleY: 1, scaleX: 1, duration: .5, ease: 'elastic.out(1,.4)' })
      .to('#deckel', { x: 96, y: -210, rotation: 320, transformOrigin: '50% 50%', duration: .7, ease: 'power2.out' }, '<').to('#hase', { y: 0, duration: .9, ease: 'elastic.out(1,.35)' }, '<')
      .fromTo('.fetzen', { opacity: 1, x: 0, y: 0 }, { x: () => rnd(-170, 170), y: () => rnd(-150, -40), rotation: () => rnd(-400, 400), duration: .6, ease: 'power3.out' }, '<').to('.fetzen', { y: '+=230', rotation: '+=300', duration: 1.3, ease: 'power1.in' }, '<.6').to('.loeffel', { rotation: i => i ? 22 : -22, transformOrigin: '50% 100%', duration: .18, repeat: 5, yoyo: true, ease: 'sine.inOut' }, '<').to('#hase', { rotation: 9, svgOrigin: '180 200', duration: .25, repeat: 3, yoyo: true, ease: 'sine.inOut' }, '<');
  },
  fail: () => gsap.timeline().to('#kiste', { rotation: 5, svgOrigin: '180 218', duration: .07, repeat: 9, yoyo: true }).to('#kiste', { rotation: 0, svgOrigin: '180 218', duration: .07 }).to('.kerze', { opacity: 0, duration: .1, repeat: 3, yoyo: true }, 0)
};

// Pigeon and a hungry letterbox
const post = {
  art: svg(`<defs><linearGradient id="m1" x2="0" y2="1"><stop stop-color="#ff9e7a"/><stop offset="1" stop-color="#ffe9bf"/></linearGradient><linearGradient id="m2" x2="0" y2="1"><stop stop-color="#ffd43b"/><stop offset="1" stop-color="#f2a900"/></linearGradient></defs>
    <rect width="360" height="260" fill="url(#m1)"/><circle cx="64" cy="52" r="24" fill="#fff6d0"/>${[[150, 44], [320, 60]].map(([x, y]) => `<g class="pwolke" fill="#fff" opacity=".8"><circle cx="${x - 18}" cy="${y + 4}" r="11"/><circle cx="${x}" cy="${y}" r="16"/><circle cx="${x + 18}" cy="${y + 4}" r="11"/></g>`).join('')}
    ${[[0, 74, '#c4574f'], [62, 94, '#5b8c85'], [124, 66, '#e0a458'], [298, 84, '#6a5d9e']].map(([x, h, c]) => `<rect x="${x}" y="${200 - h}" width="60" height="${h}" fill="${c}"/><path d="M${x - 4} ${200 - h}l34-28 34 28z" fill="#7a3f35"/><rect x="${x + 10}" y="${214 - h}" width="14" height="17" fill="#fff0c2"/><rect x="${x + 36}" y="${214 - h}" width="14" height="17" fill="#fff0c2"/>`).join('')}
    <path d="M0 200h360v60H0z" fill="#b98a6a"/><path d="M0 200h360v6H0z" fill="#e8c9a8"/>
    <g id="kasten"><ellipse cx="236" cy="240" rx="50" ry="7" fill="#5d3b28" opacity=".5"/><path d="M228 190h16v48h-16z" fill="#6b4a38"/><path d="M186 196v-64q0-34 50-34t50 34v64z" fill="url(#m2)" stroke="#c98500" stroke-width="3"/><circle cx="216" cy="122" r="10" fill="#fff"/><circle cx="256" cy="122" r="10" fill="#fff"/><circle class="ppup" cx="214" cy="121" r="4.5" fill="#222"/><circle class="ppup" cx="254" cy="121" r="4.5" fill="#222"/>
      <path id="schlitz" d="M204 150Q236 144 268 150Q236 158 204 150z" fill="#4a2a10" stroke="#7a4a00" stroke-width="3"/><rect x="221" y="173" width="30" height="18" rx="2" fill="#fff"/><path d="M221 174l15 10 15-10" stroke="#c98500" stroke-width="2" fill="none"/><path id="fahne" d="M286 150v-6h30v16h-24" fill="#e11d48" stroke="#e11d48" stroke-width="4" stroke-linejoin="round"/></g>
    <g id="taube"><g class="tbob"><path d="M50 118q-18-4-26-14 22-4 34 4z" fill="#7d8fb3"/><ellipse cx="78" cy="122" rx="32" ry="19" fill="#9fb0d1"/><circle cx="108" cy="104" r="14" fill="#8296bd"/><path d="M120 102l14 5-14 5z" fill="#ff9f43"/><circle cx="112" cy="101" r="3" fill="#222"/><path d="M94 96q0-16 16-16t16 12z" fill="#1f3c88"/><path d="M120 92h12" stroke="#facc15" stroke-width="4" stroke-linecap="round"/><path id="tfl" d="M88 118Q62 62 34 72 48 104 72 126z" fill="#c3cfe8"/><path d="M74 138v10M86 138v10" stroke="#ff9f43" stroke-width="4" stroke-linecap="round"/></g></g>
    <g id="brief"><g class="tbob"><rect x="58" y="146" width="46" height="31" rx="3" fill="#fff" stroke="#c9b79f" stroke-width="2"/><path d="M58 148l23 17 23-17" stroke="#c9b79f" stroke-width="2.5" fill="none"/><circle cx="81" cy="166" r="5" fill="#e11d48"/></g></g>
    ${many(10, i => `<g transform="translate(236 140)"><path class="pherz" d="M0 6C-14-6-6-16 0-8 6-16 14-6 0 6z" fill="${i % 2 ? '#fb3f6c' : '#fff'}" opacity="0"/></g>`)}`),
  idle() {
    gsap.to('#tfl', { scaleY: -.7, svgOrigin: '80 120', duration: .16, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.tbob', { y: -9, duration: .6, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.ppup', { y: 3, x: -2, duration: .5, repeat: -1, yoyo: true, repeatDelay: .6 });
    gsap.to('#schlitz', { scaleY: 1.5, transformOrigin: '50% 50%', duration: .5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.pwolke', { x: -24, duration: 5, repeat: -1, yoyo: true, ease: 'sine.inOut' });
  },
  win() {
    gsap.killTweensOf('#schlitz');
    return gsap.timeline().to('#schlitz', { attr: { d: 'M204 146Q236 128 268 146Q236 184 204 146z' }, scaleY: 1, duration: .3 }).to('#taube, #brief', { x: 106, y: -62, duration: .7, ease: 'power1.inOut' }, '<')
      .to('#brief', { x: 155, y: -6, scale: .5, rotation: 200, transformOrigin: '50% 50%', duration: .4, ease: 'power1.in' }).set('#brief', { opacity: 0 }).to('#schlitz', { attr: { d: 'M204 150Q236 148 268 150Q236 154 204 150z' }, duration: .09, repeat: 4, yoyo: true })
      .to('#kasten', { scaleY: .93, svgOrigin: '236 238', duration: .09, repeat: 5, yoyo: true }, '<').to('#schlitz', { attr: { d: 'M204 144Q236 154 268 144Q236 178 204 144z' }, duration: .15 }).to('#fahne', { rotation: -90, svgOrigin: '286 156', duration: .5, ease: 'back.out(3)' }, '<').fromTo('.pherz', { opacity: 1, x: 0, y: 0, scale: .3 }, { x: i => (i - 4.5) * 17, y: () => rnd(-110, -50), scale: 1.8, opacity: 0, duration: 1, stagger: .03, ease: 'power2.out' }, '<').to('#taube', { x: 330, y: -150, duration: .9, ease: 'power1.in' }, '<');
  },
  fail: () => gsap.timeline().to('#kasten', { rotation: -5, svgOrigin: '236 238', duration: .09, repeat: 5, yoyo: true }).to('#kasten', { rotation: 0, svgOrigin: '236 238', duration: .09 }).to('#taube', { x: -18, y: -20, duration: .2, repeat: 1, yoyo: true, ease: 'power2.out' }, 0).to('#brief', { rotation: 20, transformOrigin: '50% 0%', duration: .12, repeat: 5, yoyo: true }, 0).to('#brief', { rotation: 0, duration: .1 })
};

// Piggy bank
const money = {
  art: svg(`<defs><linearGradient id="n1" x2="0" y2="1"><stop stop-color="#0b4f4a"/><stop offset="1" stop-color="#15a37f"/></linearGradient><radialGradient id="n2" cx=".4" cy=".3"><stop stop-color="#ffc2d8"/><stop offset="1" stop-color="#f06595"/></radialGradient><radialGradient id="n3"><stop stop-color="#fff9c4" stop-opacity=".8"/><stop offset="1" stop-color="#fff9c4" stop-opacity="0"/></radialGradient></defs>
    <rect width="360" height="260" fill="url(#n1)"/>${many(15, i => `<text x="${20 + i % 5 * 78 + (i / 5 | 0) % 2 * 36}" y="${46 + (i / 5 | 0) * 62}" font-family="sans-serif" font-weight="800" font-size="30" fill="#fff" opacity=".06">€</text>`)}<circle id="nschein" cx="180" cy="140" r="130" fill="url(#n3)" opacity=".4"/>
    <path d="M0 212h360v48H0z" fill="#8a4f33"/><path d="M0 212h360v6H0z" fill="#c98556"/>${[[56, 4], [312, 2]].map(([x, n]) => many(n, i => `<ellipse cx="${x}" cy="${213 - i * 8}" rx="22" ry="7" fill="#e0a100"/><ellipse cx="${x}" cy="${210 - i * 8}" rx="22" ry="7" fill="#ffd43b"/>`)).join('')}
    ${many(9, () => `<g class="muenze" opacity="0"><circle cx="176" cy="40" r="14" fill="#ffd43b" stroke="#e0a100" stroke-width="3"/><text x="176" y="47" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="18" fill="#b87900">€</text></g>`)}
    <g id="sau"><ellipse cx="180" cy="216" rx="80" ry="7" fill="#3b1d10" opacity=".5"/><path d="M134 190v18M160 196v14M200 196v14M226 190v18" stroke="#d6487c" stroke-width="17" stroke-linecap="round"/><path id="ringel" d="M106 148q-18 0-14-14t12-2-12 14-10-4" stroke="#f06595" stroke-width="6" fill="none" stroke-linecap="round"/><ellipse cx="178" cy="148" rx="78" ry="56" fill="url(#n2)"/><path d="M156 94h42" stroke="#8a2350" stroke-width="7" stroke-linecap="round"/><path d="M122 124q10-18 28-24" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".6"/>
      <path d="M204 102q2-26 28-24 2 20-14 32z" fill="#f06595"/><path d="M240 108q14-18 30-8-4 18-22 22z" fill="#f06595"/><circle class="seye" cx="216" cy="134" r="5.5" fill="#3b0f22"/><circle class="seye" cx="248" cy="136" r="5.5" fill="#3b0f22"/><ellipse cx="234" cy="154" rx="20" ry="15" fill="#ff8fb5"/><ellipse cx="227" cy="154" rx="4" ry="6" fill="#b8325f"/><ellipse cx="241" cy="154" rx="4" ry="6" fill="#b8325f"/><path id="smund" d="M222 177q10-5 20 0" stroke="#8a2350" stroke-width="4" fill="none" stroke-linecap="round"/>
      <g id="nbrille" opacity="0"><path d="M200 128h64" stroke="#16182b" stroke-width="5"/><path d="M203 128h26v8q0 10-12 10t-14-10zM235 128h26v8q0 10-13 10t-13-10z" fill="#16182b"/><path d="M208 132l7 7M240 132l7 7" stroke="#fff" stroke-width="2.5" opacity=".7"/></g></g>
    <g id="motte" opacity="0"><path class="mfl" d="M176 84q-22-18-26-2 4 16 26 8zM180 84q22-18 26-2-4 16-26 8z" fill="#d8cbb0"/><path d="M178 78v18" stroke="#7a6a4f" stroke-width="5" stroke-linecap="round"/></g>
    ${many(10, i => `<g transform="translate(${178 + 112 * Math.cos(i * .628)} ${134 + 78 * Math.sin(i * .628)})"><path class="nblink" d="M0-9l2.6 6.4L9 0l-6.4 2.6L0 9l-2.6-6.4L-9 0l6.4-2.6z" fill="#fff3a6" opacity="0"/></g>`)}`),
  idle() {
    gsap.to('#sau', { scaleY: .97, scaleX: 1.02, svgOrigin: '180 214', duration: .9, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('#ringel', { rotation: 20, svgOrigin: '106 148', duration: .3, repeat: -1, yoyo: true, repeatDelay: .6 });
    gsap.to('.seye', { keyframes: { scaleY: [1, .1, 1] }, transformOrigin: '50% 50%', duration: .18, repeat: -1, repeatDelay: 1.8 });
    gsap.to('#nschein', { scale: 1.15, transformOrigin: '50% 50%', duration: 1.4, repeat: -1, yoyo: true, ease: 'sine.inOut' });
    gsap.to('.mfl', { scaleX: .4, transformOrigin: '50% 50%', duration: .07, repeat: -1, yoyo: true });
  },
  win() {
    gsap.killTweensOf('#sau');
    const drop = gsap.timeline();
    $$('.muenze').forEach((coin, i) => drop.set(coin, { opacity: 1 }, i * .13).fromTo(coin, { y: -70, scaleX: 1 }, { y: 52, scaleX: .2, transformOrigin: '50% 50%', duration: .32, ease: 'power1.in' }, i * .13).set(coin, { opacity: 0 }, i * .13 + .32));
    return gsap.timeline().to('#smund', { attr: { d: 'M216 174q16 16 32 0' }, duration: .15 }).add(drop, '<').to('#sau', { scaleX: 1.1, scaleY: 1.07, svgOrigin: '180 214', duration: 1.3, ease: 'steps(9)' }, '<.25')
      .fromTo('#nbrille', { opacity: 1, y: -130, rotation: -30, transformOrigin: '50% 50%' }, { y: 0, rotation: 0, duration: .45, ease: 'bounce.out' }).to('#sau', { y: -20, duration: .18, repeat: 3, yoyo: true, ease: 'power1.out' }).fromTo('.nblink', { opacity: 1, scale: 0, transformOrigin: '50% 50%' }, { scale: 2, opacity: 0, rotation: 90, duration: .7, stagger: .04 }, '<');
  },
  fail: () => gsap.timeline().to('#sau', { rotation: 7, svgOrigin: '180 214', duration: .08, repeat: 7, yoyo: true }).to('#sau', { rotation: 0, svgOrigin: '180 214', duration: .08 }).fromTo('#motte', { opacity: 1, x: 0, y: 10 }, { keyframes: { x: [0, -30, 16, 70], y: [10, -20, -48, -90] }, duration: 1, ease: 'none' }, '<-.2').set('#motte', { opacity: 0 })
};

window.STYLISTICS_SCENES.A2 = {
    cafe, train, rain, phone, vase, alarm, rocket, lamp, snowman, goal, fishing, beach,
    kitchen, doctor, office, airport, shop, school, car, house, garden, party, post, money
};
})();
