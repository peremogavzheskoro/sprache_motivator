// Run with node test_flashcards_daily_ui.cjs. Exercises the shipped script with
// a small DOM/Telegram harness and authoritative API responses.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const elements = new Map();
function element(id) {
    const classes = new Set();
    if (!elements.has(id)) elements.set(id, {
        style: {}, dataset: {}, textContent: '', disabled: false,
        classList: { contains: c => classes.has(c), add: c => classes.add(c), remove: c => classes.delete(c),
            toggle(c, enabled) { if (enabled) classes.add(c); else classes.delete(c); } },
        addEventListener() {}, setAttribute() {}, querySelector: () => element('child'),
    });
    return elements.get(id);
}
const noop = () => {};
const alerts = [];
const telegram = {
    ready: noop, expand: noop, setHeaderColor: noop, setBackgroundColor: noop,
    showAlert: text => alerts.push(text), initData: 'test',
    HapticFeedback: { notificationOccurred: noop },
};
const context = vm.createContext({
    console: { error: noop, warn: noop, log: noop },
    window: { Telegram: { WebApp: telegram }, addEventListener: noop },
    document: { getElementById: element, querySelector: element, querySelectorAll: () => [], addEventListener: noop },
    gsap: { set: noop, from: noop, to: noop, fromTo: noop, killTweensOf: noop },
    setInterval: noop, clearInterval: noop, setTimeout: noop, clearTimeout: noop, Date, Math,
    fetch: async () => { throw new Error('Unexpected fetch'); },
});
const source = fs.readFileSync('bot/webapp/static/js/flashcards.js', 'utf8').replace(/init\(\);\s*$/, '');
vm.runInContext(source, context);
const run = code => vm.runInContext(code, context);

async function main() {
    run(`state.dashboard = { calendar_mode: true, learning_version: 2, today_new_count: 8, today_due_count: 5,
        today_learning_count: 2, remaining_cards: 15, completed_cards: 0, total_cards: 15,
        answered_attempts: 9, active_set: null }; renderDashboard();`);
    assert.equal(element('stat-learning-value').textContent, 5);
    assert.equal(element('stat-known-value').textContent, '0/15');
    assert.equal(element('start-global-study-btn').disabled, false);
    assert.match(element('dashboard-next-value').textContent, /В обучении: 2/);
    assert.match(element('dashboard-plan-note').textContent, /Показов с ответом: 9/);

    let request;
    context.fetch = async (url, options) => {
        request = JSON.parse(options.body);
        return { ok: true, json: async () => ({
            session_id: '1000:2026-09-09',
            cards: [{ _id: 'failed', set_id: 'set', set_name: 'Deck', front: 'word', back: 'answer', attempt: 6,
                requires_learning: true, success_streak: 0 }],
            dashboard: { calendar_mode: true, learning_version: 2, today_new_count: 0, today_due_count: 0,
                remaining_cards: 1, total_cards: 1, completed_cards: 0, today_learning_count: 1,
                session_state: 'ready', session_correct: 0, session_incorrect: 5, answered_attempts: 5 },
        }) };
    };
    run(`state.dailySessionId='1000:2026-09-09'; state.studyMode='global';
        state.currentCards=[{_id:'failed',attempt:5}]; state.currentCardIndex=0;`);
    await run(`handleGlobalSessionReview('dontknow')`);
    assert.deepEqual(request, { card_id: 'failed', result: 'dontknow', attempt: 5, session_id: '1000:2026-09-09' });
    assert.equal(run('state.currentCards.length'), 1);
    assert.equal(run('state.currentCards[0].attempt'), 6); // No local cap or independently shuffled queue.
    assert.match(element('study-card-context').textContent, /Успешных ответов: 0\/2/);
    assert.equal(element('start-global-study-btn').disabled, false); // Learning-only assignment can resume.
    const beforeShuffle = run('JSON.stringify(state.currentCards)');
    run('shuffleStudyCards()');
    assert.equal(run('JSON.stringify(state.currentCards)'), beforeShuffle);
    assert.equal(run('state.reviewPending'), false);
    assert.equal(alerts.length, 0);

    let calls = 0;
    let resolveResponse;
    context.fetch = () => { calls++; return new Promise(resolve => { resolveResponse = resolve; }); };
    const first = run(`handleGlobalSessionReview('know')`);
    await run(`handleGlobalSessionReview('know')`);
    assert.equal(calls, 1); // Button/swipe while pending cannot send a second answer.
    resolveResponse({ ok: true, json: async () => ({ session_id: '1000:2026-09-09',
        cards: [{ _id: 'after', set_id: 'set', set_name: 'Deck', attempt: 1 }],
        dashboard: { calendar_mode: true, today_new_count: 1, today_due_count: 0,
            session_correct: 1, session_incorrect: 2 } }) });
    await first;

    let refreshed = false;
    context.fetch = async (url, options) => {
        if (options.method === 'POST') return { ok: false, status: 409 };
        refreshed = true;
        return { ok: true, json: async () => ({ session_id: '1000:2026-09-10',
            cards: [{ _id: 'tomorrow', set_id: 'set2', set_name: 'Tomorrow', attempt: 1 }],
            dashboard: { calendar_mode: true, today_new_count: 1, today_due_count: 0 } }) };
    };
    await run(`handleGlobalSessionReview('know')`);
    assert.ok(refreshed);
    assert.equal(run('state.dailySessionId'), '1000:2026-09-10');
    assert.equal(run('state.currentCards[0]._id'), 'tomorrow');
    assert.equal(alerts.length, 0);

    const waiting = { session_id: '1000:2026-09-10', cards: [], dashboard: {
        calendar_mode: true, learning_version: 2, today_new_count: 0, today_due_count: 0,
        today_learning_count: 1, remaining_cards: 1, total_cards: 15, completed_cards: 14,
        answered_attempts: 42, session_state: 'waiting', next_available_at: new Date(Date.now() + 30000).toISOString(),
    } };
    context.fetch = async () => ({ ok: true, json: async () => waiting });
    await run(`handleGlobalSessionReview('know')`);
    assert.equal(run('state.studyMode'), 'global');
    assert.ok(element('study-screen').classList.contains('global-waiting'));
    assert.match(element('study-waiting-text').textContent, /30 с/);
    assert.match(element('study-daily-progress').textContent, /14 из 15.*42/);
    assert.equal(element('start-global-study-btn').disabled, false);
    const beforeWaitingClick = run('state.dashboard.answered_attempts');
    await run(`handleGlobalSessionReview('know')`);
    assert.equal(run('state.dashboard.answered_attempts'), beforeWaitingClick);
    // Reopening the app during a saved pause must not report completion.
    await run('startGlobalStudySession()');
    assert.equal(run('state.studyMode'), 'global');
    assert.equal(alerts.length, 0);
    context.fetch = async () => ({ ok: true, json: async () => ({ ...waiting,
        cards: [{ _id: 'last', set_id: 'set', set_name: 'Deck', attempt: 8, requires_learning: true, success_streak: 1 }],
        dashboard: { ...waiting.dashboard, session_state: 'ready', next_available_at: null },
    }) });
    await run('refreshStudySession()');
    assert.equal(element('study-screen').classList.contains('global-waiting'), false);
    assert.match(element('study-card-context').textContent, /Успешных ответов: 1\/2/);
    // A slow background GET must not overwrite the result of a newer answer.
    let resolveRefresh;
    context.fetch = (url, options) => options.method === 'POST'
        ? Promise.resolve({ ok: true, json: async () => waiting })
        : new Promise(resolve => { resolveRefresh = resolve; });
    const slowRefresh = run('refreshStudySession()');
    await run(`handleGlobalSessionReview('know')`);
    resolveRefresh({ ok: true, json: async () => ({ ...waiting, cards: [{ _id: 'stale', attempt: 8 }] }) });
    await slowRefresh;
    assert.equal(run('state.currentCards.length'), 0);
    assert.equal(run('state.dashboard.session_state'), 'waiting');
    run(`state.currentCards=[{_id:'last',attempt:9}];`);
    // Pausing while a request is in flight cannot reopen the study screen on response.
    context.fetch = () => new Promise(resolve => { resolveResponse = resolve; });
    const pendingAnswer = run(`handleGlobalSessionReview('know')`);
    run('loadSets = async () => {}; loadDashboard = async () => {}; exitStudyMode();');
    resolveResponse({ ok: true, json: async () => waiting });
    await pendingAnswer;
    assert.equal(run('state.studyMode'), 'set');
    assert.equal(run('state.currentCards.length'), 0);
    const phased = { session_id: '1000:2026-09-16', cards: [
        { _id: 'new-last', set_id: 'set', set_name: 'Deck', attempt: 2, requires_learning: true, success_streak: 1 },
    ], dashboard: { calendar_mode: true, learning_version: 3, session_state: 'ready', phase: 'learning',
        learning_total: 40, learning_completed: 39, learning_remaining: 1,
        review_total: 30, review_completed: 0, review_remaining: 30,
        today_new_count: 0, today_due_count: 30, today_learning_count: 1,
        remaining_cards: 31, total_cards: 70, completed_cards: 39, answered_attempts: 79,
    } };
    context.fetch = async () => ({ ok: true, json: async () => phased });
    await run('startGlobalStudySession()');
    assert.match(element('study-daily-progress').textContent, /Колода дня: 39 из 40/);
    assert.equal(element('card-counter').textContent, '39/40');
    assert.equal(element('stat-new-value').textContent, '39/40');
    assert.equal(element('stat-learning-value').textContent, '0/30');
    assert.doesNotMatch(element('dashboard-plan-note').textContent, /15 разных/);
    const reviews = { ...phased, cards: [{ _id: 'yesterday', set_id: 'old', set_name: 'Yesterday', attempt: 1 }],
        dashboard: { ...phased.dashboard, phase: 'review', learning_completed: 40, learning_remaining: 0,
            remaining_cards: 30, completed_cards: 40, answered_attempts: 80 } };
    context.fetch = async () => ({ ok: true, json: async () => reviews });
    await run(`handleGlobalSessionReview('know')`);
    assert.equal(run('state.studyMode'), 'global');
    assert.equal(run('state.currentCards[0]._id'), 'yesterday');
    assert.equal(element('card-counter').textContent, '0/30');
    assert.match(element('study-daily-progress').textContent, /Колода дня завершена.*по желанию/);
    assert.match(element('study-daily-progress').textContent, /Повторение: 0 из 30/);
    assert.equal(element('pause-daily-study').style.display, 'block');
    run('exitStudyMode()');
    assert.equal(run('state.studyMode'), 'set');
    await run('startGlobalStudySession()');
    assert.equal(run('state.dashboard.phase'), 'review');
    assert.equal(element('card-counter').textContent, '0/30');
    context.fetch = async () => ({ ok: true, json: async () => ({ ...reviews, cards: [],
        dashboard: { ...reviews.dashboard, phase: 'completed', session_state: 'completed',
            remaining_cards: 0, review_completed: 30, review_remaining: 0, completed_cards: 70 } }) });
    await run(`handleGlobalSessionReview('know')`);
    assert.equal(run('state.studyMode'), 'set');
    assert.match(element('session-summary').textContent, /Колода дня: 40 из 40.*Повторение: 30 из 30/);
    console.log('Flashcard UI: legacy, phased counters, automatic optional reviews, pause/resume, completion and request races passed');
}
main().catch(error => { console.error(error); process.exitCode = 1; });
