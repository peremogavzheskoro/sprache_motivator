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
        back: 'Назад', slot: 'Пропуск {n}', failed: 'Не вдалося завантажити речення. Перевірте інтернет і спробуйте ще раз.', retry: 'Спробувати ще раз',
    },
    ru: {
        title: 'Слова-ловушки', intro: 'Выберите слова, которые действительно подходят к предложению. Остальные только похожи: это ловушки.',
        A2: 'Повседневные фразы', B1: 'Приставки и управление', B2: 'Тонкие различия и устойчивые выражения',
        start: 'Начать', check: 'Проверить', next: 'Далее', finish: 'Результат', correct: 'Именно так!',
        show: '{word}: показать перевод', score: 'правильно с первой попытки', again: 'Ещё раунд', levels: 'Выбрать уровень',
        back: 'Назад', slot: 'Пропуск {n}', failed: 'Не удалось загрузить предложения. Проверьте интернет и попробуйте ещё раз.', retry: 'Попробовать ещё раз',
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
let lastWord = null;
let busy = false;
let answered = false;
let pendingLevel = null;

const t = (key, values = {}) => Object.entries(values).reduce((text, [k, v]) => text.replace(`{${k}}`, v), TEXTS[lang][key]);

function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function icon(name) {
    return element('i', `ph ph-${name}`);
}

function showScreen(id) {
    if (id !== 'play') gsap.killTweensOf('#scene *');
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

async function loadSession(level) {
    pendingLevel = level;
    $('#loader').hidden = false;
    $('#load-error').hidden = $('#retry').hidden = true;
    showScreen('loading');
    try {
        session = await api(`/api/stylistics/session${level ? `?level=${level}` : ''}`);
        lang = session.lang;
        return true;
    } catch (error) {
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
    selectLevel(session.level);
    showScreen('home');
}

function selectLevel(level) {
    session.level = level;
    $$('.level').forEach(button => button.setAttribute('aria-pressed', button.dataset.level === level));
}

async function startRound(level) {
    if (!await loadSession(level)) return;
    items = session.items;
    at = 0;
    results = [];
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
    gsap.killTweensOf('#scene *');
    $('#scene').innerHTML = STYLISTICS_SCENES[item.scene].art;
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
    gsap.set('#words, #hint', { clearProps: 'all' });
    $('#go').textContent = t('check');
    $('#go').disabled = true;
    renderBack(item);

    gsap.set('#card .card-inner', { rotationY: 0 });
    if (!calm) STYLISTICS_SCENES[item.scene].idle();
    gsap.fromTo('#card', { x: 0, y: first ? 100 : 16, scale: first ? 1 : .94, rotation: 0, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: calm ? 0 : .7, ease: 'back.out(1.6)' });
    if (!calm) gsap.from('.word', { y: 60, rotation: () => rnd(-14, 14), opacity: 0, duration: .55, stagger: .06, delay: .25, ease: 'back.out(1.8)' });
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

function renderBack(item) {
    const title = element('div', 'back-title');
    title.append(icon('check-circle'), t('correct'));
    const sentence = element('div');
    sentence.append(solvedSentence(item), element('p', 'back-tr', item.translation));
    const why = element('div', 'why');
    const isRight = ({ word }) => item.right.includes(word);
    [...item.words].sort((a, b) => isRight(b) - isRight(a)).forEach(entry => {
        const row = element('div', isRight(entry) ? 'yes' : '');
        row.append(element('b', '', entry.word), ` · ${entry.translation}`);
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
        slot.style.color = '';
        if (placed[i] !== button) return;
        slot.classList.add('full');
        if (!calm) gsap.fromTo(slot, { scale: 1.25 }, { scale: 1, duration: .5, ease: 'elastic.out(1,.4)' });
    };
    if (calm) {
        landed();
    } else {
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
    for (let i = 0; i < 26; i++) {
        const dot = element('i', 'dot');
        const angle = rnd(0, 6.28);
        const distance = rnd(50, 150);
        document.body.append(dot);
        gsap.set(dot, { left: box.left + box.width / 2, top: box.top + box.height / 2, width: rnd(4, 10), height: rnd(4, 10), background: rnd(['#10b981', '#facc15', '#38bdf8', '#ffffff']) });
        gsap.to(dot, { x: Math.cos(angle) * distance, y: Math.sin(angle) * distance + 30, scale: 0, duration: rnd(.6, 1.1), ease: 'power3.out', onComplete: () => dot.remove() });
    }
}

function playScene(timeline, onComplete) {
    timeline.eventCallback('onComplete', onComplete);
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
        api('/api/stylistics/answer', { method: 'POST', body: JSON.stringify({ id: item.id, words: placed.map(button => button.textContent) }) })
            .catch(error => console.error('Stylistics answer was not saved:', error));
    }
    slots.forEach((slot, i) => slot.classList.add(ok[i] ? 'good' : 'bad'));
    tg.HapticFeedback?.notificationOccurred(correct ? 'success' : 'error');
    const scene = STYLISTICS_SCENES[item.scene];
    if (!correct) {
        if (!calm) gsap.fromTo(slots.filter((_, i) => !ok[i]), { x: -7 }, { x: 7, duration: .06, repeat: 7, yoyo: true, onComplete: () => gsap.set(slots, { x: 0 }) });
        playScene(scene.fail(), () => setTimeout(() => {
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
    playScene(scene.win(), () => {
        gsap.to('#words, #hint', { height: 0, minHeight: 0, marginTop: -14, opacity: 0, duration: calm ? 0 : .5, delay: .35 });
        gsap.to('#card .card-inner', {
            rotationY: 180, duration: calm ? 0 : .8, delay: .35, ease: 'back.out(1.2)',
            onComplete() {
                busy = false;
                $('#go').textContent = t(at + 1 < items.length ? 'next' : 'finish');
            },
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
$('#go').onclick = () => { if (!busy) (answered ? next : check)(); };

openHome();
