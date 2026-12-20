// Stylistics Mini App: pick the words that fit the sentence.
const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();
tg.setHeaderColor('#0e100f');
tg.setBackgroundColor('#0e100f');
try { tg.disableVerticalSwipes?.(); } catch (error) { console.warn('Vertical swipe lock is not available:', error); }

const TEXTS = {
    uk: {
        title: 'Слова-пастки', intro: 'Оберіть слова, які справді підходять до речення. Решта лише схожі: це пастки.',
        A2: 'Щоденні фрази', B1: 'Префікси й керування', B2: 'Тонкі відмінності та сталі вислови',
        start: 'Почати', check: 'Перевірити', next: 'Далі', finish: 'Результат', correct: 'Саме так!',
        show: '{word}: показати переклад', score: 'правильно з першої спроби', again: 'Ще раунд', levels: 'Обрати рівень',
        back: 'Назад', sound: 'Звук', slot: 'Пропуск {n}', failed: 'Не вдалося завантажити речення. Перевірте інтернет і спробуйте ще раз.', retry: 'Спробувати ще раз',
    },
    ru: {
        title: 'Слова-ловушки', intro: 'Выберите слова, которые действительно подходят к предложению. Остальные только похожи: это ловушки.',
        A2: 'Повседневные фразы', B1: 'Приставки и управление', B2: 'Тонкие различия и устойчивые выражения',
        start: 'Начать', check: 'Проверить', next: 'Далее', finish: 'Результат', correct: 'Именно так!',
        show: '{word}: показать перевод', score: 'правильно с первой попытки', again: 'Ещё раунд', levels: 'Выбрать уровень',
        back: 'Назад', sound: 'Звук', slot: 'Пропуск {n}', failed: 'Не удалось загрузить предложения. Проверьте интернет и попробуйте ещё раз.', retry: 'Попробовать ещё раз',
    },
};
const LEVEL_COLORS = { A2: '#38bdf8', B1: '#facc15', B2: '#fb7185' };

const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const rnd = gsap.utils.random;
const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

let lang = (tg.initDataUnsafe?.user?.language_code || '').startsWith('ru') ? 'ru' : 'uk';
let session = null;
let items = [];
let at = 0;
let placed = [];
let results = [];
let streak = 0;
let lastWord = null;
let busy = false;
let answered = false;
let pendingLevel = null;
let idle = null;
let saving = Promise.resolve();
const rounds = {};
const scripts = {};

const t = (key, values = {}) => Object.entries(values).reduce((text, [k, v]) => text.replace(`{${k}}`, v), TEXTS[lang][key]);

function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

const ICONS = {
    'arrow-left': 'M20 12H4m7-7l-7 7 7 7',
    'check-circle': 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm-4 9.5l2.7 2.7L16 10',
    eye: 'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
    sound: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11',
    'sound-off': 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5m0-5l-5 5',
    translate: 'M3 6h11M8.5 3.5V6M12 6c-1 4.5-4.5 8-8.5 9.5M6 9c1.2 3 3.8 5.5 7 6.5M12.5 20.5l4.3-9.5 4.2 9.5M14 17.5h5.6',
};

function icon(name) {
    const node = element('span', 'icon');
    node.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
    return node;
}

// The endless scene loop makes the phone redraw the whole picture, so it rests while a card or a word is moving.
function startIdle(item) {
    if (calm) return;
    idle = gsap.context(() => scenes()[item.scene].idle(), '#scene');
}

function pauseIdle(paused) {
    idle?.data.forEach(animation => animation.paused?.(paused));
}

function scenes() {
    return STYLISTICS_SCENES[session.level];
}

function showScreen(id) {
    if (id !== 'play') stopScene();
    $$('.screen').forEach(screen => screen.classList.toggle('active', screen.id === id));
}

async function api(path, options = {}) {
    const response = await fetch(path, {
        ...options,
        headers: { 'X-Telegram-Init-Data': tg.initData, 'Content-Type': 'application/json' },
    });
    if (!response.ok) throw new Error(`${path}: ${response.status}`);
    return response.json();
}

function stopScene() {
    gsap.killTweensOf('#scene *');
    idle = null;
}

// Every level has its own pictures; a level's file is loaded once and then kept in the browser cache.
function loadScenes(level) {
    scripts[level] ??= new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = $('#app').dataset[level.toLowerCase()];
        script.onload = resolve;
        script.onerror = () => {
            script.remove();
            delete scripts[level];
            reject(new Error(`${level}: scenes were not loaded`));
        };
        document.head.append(script);
    });
    return scripts[level];
}

// Fetch a round before the user asks for it, so that it opens at once.
function prepareRound(level) {
    rounds[level] ??= saving
        .then(() => Promise.all([api(`/api/stylistics/session?level=${level}`), loadScenes(level)]))
        .then(([data]) => data);
    rounds[level].catch(() => { delete rounds[level]; });
    return rounds[level];
}

async function loadSession(level) {
    pendingLevel = level;
    $('#loader').hidden = false;
    $('#load-error').hidden = $('#retry').hidden = true;
    const waiting = setTimeout(() => showScreen('loading'), 150);
    try {
        const ready = level ? prepareRound(level) : saving.then(() => api('/api/stylistics/session'));
        if (level) delete rounds[level];
        session = await ready;
        clearTimeout(waiting);
        lang = session.lang;
        return true;
    } catch (error) {
        clearTimeout(waiting);
        showScreen('loading');
        console.error('Stylistics session failed:', error);
        $('#loader').hidden = true;
        $('#load-error').textContent = t('failed');
        $('#retry').textContent = t('retry');
        $('#load-error').hidden = $('#retry').hidden = false;
        return false;
    }
}

// ---------- Level choice ----------
async function openHome() {
    if (!await loadSession(null)) return;
    document.documentElement.lang = lang;
    document.title = $('#home h1').textContent = t('title');
    $('#home-text').textContent = t('intro');
    $('#start').textContent = t('start');
    $('#leave').setAttribute('aria-label', t('back'));
    $('#sound').setAttribute('aria-label', t('sound'));
    $('#levels').replaceChildren(...Object.entries(session.levels).map(([level, { known, total }]) => {
        const button = element('button', 'level');
        button.type = 'button';
        button.dataset.level = level;
        button.style.setProperty('--level', LEVEL_COLORS[level]);
        button.style.setProperty('--known', `${known / total * 100}%`);
        button.append(element('b', '', level), element('span', '', t(level)), element('em', '', `${known}/${total}`), element('i'));
        button.onclick = () => selectLevel(level);
        return button;
    }));
    Object.keys(rounds).forEach(level => delete rounds[level]);
    const first = session;
    rounds[first.level] = loadScenes(first.level).then(() => first);
    selectLevel(session.level);
    showScreen('home');
}

function selectLevel(level) {
    session.level = level;
    $$('.level').forEach(button => button.setAttribute('aria-pressed', button.dataset.level === level));
    prepareRound(level).catch(error => console.warn('Round is not ready yet:', error));
}

async function startRound(level) {
    if (!await loadSession(level)) return;
    items = session.items;
    at = 0;
    results = [];
    streak = 0;
    busy = false;
    showScreen('play');
    renderCard(true);
}

// ---------- Card ----------
function renderCard(first) {
    const item = items[at];
    placed = item.right.map(() => null);
    lastWord = null;
    answered = false;
    stopScene();
    $('#scene').innerHTML = scenes()[item.scene].art;
    $('#count').textContent = `${at + 1}/${items.length}`;
    $('#mode').textContent = session.level;

    const sentence = $('#sentence');
    sentence.replaceChildren();
    // Punctuation right after a gap stays on the same line as the gap.
    const marks = item.text.map((part, i) => (i ? part.match(/^[.,!?]*/)[0] : ''));
    item.text.forEach((part, i) => {
        sentence.append(part.slice(marks[i].length));
        if (i < item.right.length) {
            const slot = element('button', 'slot');
            slot.type = 'button';
            slot.setAttribute('aria-label', t('slot', { n: i + 1 }));
            slot.onclick = () => takeBack(i);
            const unit = element('span', 'gap-unit');
            unit.append(slot, marks[i + 1]);
            sentence.append(unit);
        }
    });
    sentence.parentElement.classList.toggle('long', item.text.join('').length > 46);

    $('#words').replaceChildren(...item.words.map(({ word }) => {
        const button = element('button', 'word', word);
        button.type = 'button';
        button.onclick = () => place(button);
        return button;
    }));
    gsap.set('#words, #hint, #card .card-front', { clearProps: 'all' });
    $('#go').textContent = t('check');
    $('#go').disabled = true;
    renderBack(item);

    gsap.set('#card .card-inner', { rotationY: 0 });
    gsap.fromTo('#card', { x: 0, y: first ? 100 : 16, scale: first ? 1 : .94, rotation: 0, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: calm ? 0 : .5, ease: 'back.out(1.4)', onComplete: () => startIdle(item) });
    if (!calm) gsap.from('.word', { y: 50, rotation: () => rnd(-12, 12), opacity: 0, duration: .4, stagger: .04, delay: .1, ease: 'back.out(1.6)' });
}

function solvedSentence(item) {
    const line = element('p', 'back-de');
    line.lang = 'de';
    item.text.forEach((part, i) => {
        line.append(part);
        if (item.right[i]) line.append(element('b', '', item.right[i]));
    });
    return line;
}

// Longest common subsequence: which letters of both words are the same.
function sameLetters(a, b) {
    const size = Array.from({ length: a.length + 1 }, () => Array(b.length + 1).fill(0));
    for (let i = a.length - 1; i >= 0; i--) {
        for (let j = b.length - 1; j >= 0; j--) {
            size[i][j] = a[i] === b[j] ? size[i + 1][j + 1] + 1 : Math.max(size[i + 1][j], size[i][j + 1]);
        }
    }
    const inA = new Set();
    const inB = new Set();
    for (let i = 0, j = 0; i < a.length && j < b.length;) {
        if (a[i] === b[j]) { inA.add(i++); inB.add(j++); }
        else if (size[i + 1][j] >= size[i][j + 1]) i++;
        else j++;
    }
    return [inA, inB];
}

function markLetters(word, same) {
    const node = element('b');
    [...word].forEach((letter, i) => node.append(same.has(i) ? letter : element('mark', '', letter)));
    return node;
}

// A lookalike is shown next to the right word with the different letters marked.
function wordTitle(word, right) {
    const twin = (right || [])
        .map(other => [other, ...sameLetters(word, other)])
        .sort((a, b) => b[1].size / b[0].length - a[1].size / a[0].length)[0];
    const longest = twin ? Math.max(word.length, twin[0].length) : 0;
    const oneLetter = longest > 2 && longest - twin[1].size === 1;
    if (!oneLetter && (!twin || twin[1].size < 4 || twin[1].size / longest < .7)) return [element('b', '', word)];
    const other = markLetters(twin[0], twin[2]);
    other.className = 'twin';
    return [markLetters(word, twin[1]), ' ≠ ', other];
}

function renderBack(item) {
    const title = element('div', 'back-title');
    title.append(icon('check-circle'), t('correct'));
    const sentence = element('div');
    sentence.append(solvedSentence(item), element('p', 'back-tr', item.translation));
    const why = element('div', 'why');
    const isRight = ({ word }) => item.right.includes(word);
    [...item.words].sort((a, b) => isRight(b) - isRight(a)).forEach(entry => {
        const row = element('div', isRight(entry) ? 'yes' : '');
        row.append(...wordTitle(entry.word, isRight(entry) ? null : item.right), ` · ${entry.translation}`);
        if (entry.note) row.append(element('br'), entry.note);
        why.append(row);
    });
    $('#back').replaceChildren(title, sentence, why);
    $('#back').scrollTop = 0;
}

function place(button) {
    const i = placed.indexOf(null);
    if (busy || answered || i < 0) return;
    const slot = $$('.slot')[i];
    const from = button.getBoundingClientRect();
    const flying = button.cloneNode(true);
    placed[i] = button;
    button.classList.add('used');
    slot.textContent = button.textContent;
    const to = slot.getBoundingClientRect();
    const landed = () => {
        flying.remove();
        if (!$('.fly') && !answered) pauseIdle(false);
        slot.style.color = '';
        if (placed[i] !== button) return;
        slot.classList.add('full');
        if (!calm) gsap.fromTo(slot, { scale: 1.25 }, { scale: 1, duration: .5, ease: 'elastic.out(1,.4)' });
    };
    if (calm) {
        landed();
    } else {
        pauseIdle(true);
        slot.style.color = 'transparent';
        flying.classList.add('fly');
        document.body.append(flying);
        gsap.set(flying, { left: from.left, top: from.top, width: from.width, height: from.height, padding: 0 });
        const dx = to.left + to.width / 2 - from.left - from.width / 2;
        const dy = to.top + to.height / 2 - from.top - from.height / 2;
        gsap.timeline({ onComplete: landed })
            .to(flying, { x: dx, duration: .42, ease: 'power1.inOut' }, 0)
            .to(flying, { y: dy - 46, rotation: dx > 0 ? 12 : -12, scale: 1.12, duration: .26, ease: 'power2.out' }, 0)
            .to(flying, { y: dy, rotation: 0, scale: .9, duration: .16, ease: 'power2.in' }, .26);
    }
    tg.HapticFeedback?.impactOccurred('light');
    sound.play('pick', i);
    lastWord = button.textContent;
    $('#hint').replaceChildren(icon('eye'), t('show', { word: lastWord }));
    $('#hint').style.visibility = 'visible';
    $('#go').disabled = placed.includes(null);
}

function takeBack(i) {
    if (busy || answered || !placed[i]) return;
    const button = placed[i];
    const slot = $$('.slot')[i];
    placed[i] = null;
    slot.textContent = '';
    slot.className = 'slot';
    button.classList.remove('used');
    if (!calm) gsap.fromTo(button, { scale: .6 }, { scale: 1, duration: .5, ease: 'elastic.out(1,.5)' });
    $('#go').disabled = true;
}

function sparks(target) {
    const box = target.getBoundingClientRect();
    for (let i = 0; i < 16; i++) {
        const dot = element('i', 'dot');
        const angle = rnd(0, 6.28);
        const distance = rnd(50, 150);
        document.body.append(dot);
        gsap.set(dot, { left: box.left + box.width / 2, top: box.top + box.height / 2, width: rnd(4, 10), height: rnd(4, 10), background: rnd(['#10b981', '#facc15', '#38bdf8', '#ffffff']) });
        gsap.to(dot, { x: Math.cos(angle) * distance, y: Math.sin(angle) * distance + 30, scale: 0, duration: rnd(.6, 1.1), ease: 'power3.out', onComplete: () => dot.remove() });
    }
}

// Scenes have ids of their own (#back, #card...), so their selectors must never reach the rest of the page.
function playScene(animate, onComplete) {
    let timeline;
    gsap.context(() => { timeline = animate(); }, '#scene');
    // GSAP runs callbacks inside the same scope; the card itself is animated after leaving it.
    timeline.eventCallback('onComplete', () => queueMicrotask(onComplete));
    if (calm) timeline.progress(1);
}

function check() {
    const item = items[at];
    const slots = $$('.slot');
    const ok = placed.map((button, i) => button.textContent === item.right[i]);
    const correct = ok.every(Boolean);
    busy = true;
    if (results[at] === undefined) {
        // Only the first attempt counts; a failed save must not interrupt the round.
        results[at] = correct;
        streak = correct ? streak + 1 : 0;
        const answer = { id: item.id, words: placed.map(button => button.textContent) };
        saving = saving.then(() => api('/api/stylistics/answer', { method: 'POST', body: JSON.stringify(answer) }))
            .catch(error => console.error('Stylistics answer was not saved:', error));
    }
    slots.forEach((slot, i) => slot.classList.add(ok[i] ? 'good' : 'bad'));
    tg.HapticFeedback?.notificationOccurred(correct ? 'success' : 'error');
    sound.play(correct ? 'right' : 'wrong', streak);
    const scene = scenes()[item.scene];
    if (!idle) startIdle(item);
    pauseIdle(false);
    if (!correct) {
        if (!calm) gsap.fromTo(slots.filter((_, i) => !ok[i]), { x: -7 }, { x: 7, duration: .06, repeat: 7, yoyo: true, onComplete: () => gsap.set(slots, { x: 0 }) });
        playScene(scene.fail, () => setTimeout(() => {
            busy = false;
            slots.forEach((slot, i) => { slot.classList.remove('good'); if (!ok[i]) takeBack(i); });
        }, calm ? 700 : 0));
        return;
    }
    answered = true;
    $('#hint').style.visibility = 'hidden';
    if (!calm) {
        slots.forEach(sparks);
        gsap.fromTo(slots, { scale: 1.3 }, { scale: 1, duration: .6, ease: 'elastic.out(1,.4)' });
    }
    playScene(scene.win, () => {
        pauseIdle(true);
        // The card grows once, while it is edge-on: resizing it in every frame would redraw the picture each time.
        const half = calm ? 0 : .28;
        gsap.timeline({ delay: calm ? 0 : .25 })
            .to('#words, #hint', { opacity: 0, duration: half })
            .to('#card .card-inner', { rotationY: 90, duration: half, ease: 'power2.in' }, 0)
            .set('#card .card-front', { visibility: 'hidden' })
            .set('#words, #hint', { display: 'none' })
            .to('#card .card-inner', { rotationY: 180, duration: half * 1.7, ease: 'back.out(1.4)' })
            .add(() => {
                busy = false;
                $('#go').textContent = t(at + 1 < items.length ? 'next' : 'finish');
            });
    });
}

function next() {
    busy = true;
    gsap.to('#card', {
        x: -window.innerWidth, rotation: -18, opacity: 0, duration: calm ? 0 : .4, ease: 'power2.in',
        onComplete() {
            busy = false;
            at += 1;
            if (at < items.length) renderCard(false);
            else showResult();
        },
    });
}

function showResult() {
    $('#score').textContent = `${results.filter(Boolean).length}/${items.length}`;
    $('#score-text').textContent = t('score');
    $('#again').textContent = t('again');
    $('#to-levels').textContent = t('levels');
    // Sentences with a mistake come first: they are the ones worth rereading.
    const order = items.map((_, i) => i).sort((a, b) => results[a] - results[b]);
    $('#review').replaceChildren(...order.map(i => {
        const row = element('div', results[i] ? 'ok' : '');
        row.append(solvedSentence(items[i]), element('p', 'back-tr', items[i].translation));
        return row;
    }));
    showScreen('done');
    sound.play('finish', results.every(Boolean));
    prepareRound(session.level).catch(error => console.warn('Round is not ready yet:', error));
}

$('#start').onclick = () => startRound(session.level);
$('#again').onclick = () => startRound(session.level);
$('#to-levels').onclick = openHome;
$('#retry').onclick = () => (pendingLevel ? startRound(pendingLevel) : openHome());
$('#leave').onclick = () => { if (!busy) openHome(); };
$('#hint').onclick = () => {
    const entry = items[at].words.find(({ word }) => word === lastWord);
    $('#hint').replaceChildren(icon('translate'), `${entry.word}: ${entry.translation}`);
};
$('#leave').append(icon('arrow-left'));
function renderSoundButton() {
    $('#sound').replaceChildren(icon(sound.muted ? 'sound-off' : 'sound'));
    $('#sound').setAttribute('aria-pressed', !sound.muted);
}
$('#sound').onclick = () => {
    sound.setMuted(!sound.muted);
    renderSoundButton();
    sound.play('pick');
};
renderSoundButton();
$('#go').onclick = () => { if (!busy) (answered ? next : check)(); };

openHome();
