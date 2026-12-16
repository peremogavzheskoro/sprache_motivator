// Voice lifecycle with mocked devices/providers; the shipped daily review path is exercised.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const elements = new Map();
const handlers = new Map();
const noop = () => {};
function element(id) {
    if (!elements.has(id)) {
        const classes = new Set();
        elements.set(id, { textContent: '', style: {}, hidden: false, value: 'front', options: [{}, {}],
            dataset: {}, disabled: false, classList: { add: c => classes.add(c), remove: c => classes.delete(c),
                contains: c => classes.has(c), toggle(c, on) { if (on) classes.add(c); else classes.delete(c); } },
            addEventListener(event, fn) { handlers.set(`${id}:${event}`, fn); },
            setAttribute: noop, querySelector: () => element('child'), blur: noop,
        });
    }
    return elements.get(id);
}
let now = 1000, transcript = 'дом', failCheck = false, failReview = false;
let callbacks = new Map(), timerId = 0, requests = [], reviews = [], stoppedTracks = 0;
let currentRecorder, activeTracks = 0, failPlayback = false, failAnswerPlayback = false, latestContext, microphoneRequests = 0;
const tracks = new Set();
const assertMuted = () => assert.equal([...tracks].some(track => !track.stopped && track.enabled), false,
    'Microphone must be muted during playback/pause');
let blobId = 0;
let pauseThinking = false, pauseCue = false, pauseResultCue = false, failResultCue = false;
const blobs = new Map();
const mediaURLs = {
    createObjectURL(blob) { const url = 'blob:test-' + ++blobId; blobs.set(url, blob); return url; },
    revokeObjectURL(url) { blobs.delete(url); },
};
const stream = () => {
    activeTracks++;
    const track = { enabled: false, stopped: false, stop() {
        if (!this.stopped) { stoppedTracks++; activeTracks--; this.stopped = true; }
    } };
    tracks.add(track);
    return { getTracks: () => [track], getAudioTracks: () => [track] };
};
class Clock extends Date { static now() { return now; } }
class AudioContext {
    state = 'running'; destination = {};
    constructor() { latestContext = this; }
    resume() { this.state = 'running'; return Promise.resolve(); }
    suspend() { this.state = 'suspended'; return Promise.resolve(); }
    close() { this.state = 'closed'; return Promise.resolve(); }
    decodeAudioData() { return Promise.resolve({}); }
    createBufferSource() { throw new Error('Speech must use the reusable media player'); }
    createMediaStreamSource() { return { connect: noop, disconnect: noop }; }
    createAnalyser() { return { disconnect: noop, getFloatTimeDomainData(data) { data.fill(currentRecorder?.ticks < 3 ? .1 : 0); } }; }
}
class Audio {
    setAttribute() {}
    removeAttribute() { this.src = ''; }
    load() {}
    pause() { this.paused = true; }
    play() {
        assertMuted();
        assert.equal(this.muted, false);
        assert.equal(this.volume, 1);
        this.paused = false;
        if (this.src.startsWith('data:')) return Promise.resolve();
        if (blobs.get(this.src)?.type === 'audio/wav') {
            const size = blobs.get(this.src).size;
            const kind = size === 44 + 2 * Math.round(22050 * .65) ? 'feedback-know'
                : size === 44 + 2 * Math.round(22050 * .8) ? 'feedback-dontknow' : 'cue';
            requests.push(kind);
            if ((pauseCue && kind === 'cue') || (pauseResultCue && kind.startsWith('feedback-'))) {
                setImmediate(() => run('window.flashcardsVoice.pause()'));
            }
            if (failResultCue && kind.startsWith('feedback-')) return Promise.reject(new Error('Playback failure'));
        }
        if (failPlayback || (failAnswerPlayback && requests.at(-1) === 'answer')) {
            return Promise.reject(new DOMException('Autoplay blocked', 'NotAllowedError'));
        }
        setImmediate(() => {
            if (!this.paused) { requests.push('playback-ended'); this.onended?.(); }
        });
        return Promise.resolve();
    }
}
class MediaRecorder {
    static isTypeSupported() { return true; }
    state = 'inactive'; ticks = 0;
    constructor(stream, options) { this.mimeType = options.mimeType; }
    start() {
        assert.equal(latestContext.state, 'running', 'Recording context must resume after microphone acquisition');
        this.state = 'recording'; currentRecorder = this;
        const tick = () => {
            if (this.state !== 'recording') return;
            this.ticks++; now += 100;
            for (const fn of [...callbacks.values()]) fn();
            setImmediate(tick);
        };
        setImmediate(tick);
    }
    stop() {
        this.state = 'inactive';
        this.ondataavailable({ data: new Blob(['audio']) });
        setImmediate(() => this.onstop?.());
    }
}
const docEvents = new Map();
const context = vm.createContext({
    console: { ...console, error: noop }, AbortController, DOMException, Blob, FormData, Float32Array, Promise, Audio, URL: mediaURLs,
    Date: Clock, Math, setTimeout(fn, delay) {
        if (delay === 2000 && pauseThinking) {
            const timer = setTimeout(fn, delay);
            setImmediate(() => run('window.flashcardsVoice.pause()'));
            return timer;
        }
        return setTimeout(fn, delay === 2000 ? 1 : delay);
    }, clearTimeout,
    setInterval(fn) { const id = ++timerId; callbacks.set(id, fn); return id; },
    clearInterval(id) { callbacks.delete(id); },
    localStorage: { getItem: () => null, setItem: noop },
    navigator: { audioSession: {}, mediaDevices: { getUserMedia: async () => {
        microphoneRequests++;
        latestContext.state = 'suspended';
        return stream();
    } } },
    MediaRecorder,
    window: { AudioContext, MediaRecorder, addEventListener: noop, innerWidth: 400,
        Telegram: { WebApp: { ready: noop, expand: noop, setHeaderColor: noop, setBackgroundColor: noop,
            initData: 'auth', showAlert: noop, HapticFeedback: { notificationOccurred: noop, impactOccurred: noop } } } },
    document: { hidden: false, getElementById: element, querySelector: element, querySelectorAll: () => [],
        addEventListener(name, fn) { docEvents.set(name, fn); } },
    gsap: { set: noop, from: noop, to: noop, fromTo: noop, killTweensOf: noop },
    fetch: async (url, options = {}) => {
        if (url.endsWith('/voice/status')) return { ok: true, json: async () => ({ available: true }) };
        if (url.endsWith('/voice/speech')) {
            requests.push(JSON.parse(options.body).role);
            return { ok: true, blob: async () => new Blob(['mp3'], {type: 'audio/mpeg'}) };
        }
        if (url.endsWith('/voice/check')) {
            requests.push('check');
            return failCheck ? { ok: false, status: 503 } : { ok: true, json: async () => ({ transcript,
                result: transcript === 'дом' ? 'know' : 'dontknow', answer: 'дом' }) };
        }
        if (url.endsWith('/session/review')) {
            const body = JSON.parse(options.body); reviews.push(body); requests.push('review');
            if (failReview) return { ok: false, status: 503 };
            return { ok: true, json: async () => ({ session_id: 'daily', cards: [],
                dashboard: { calendar_mode: true, session_state: 'waiting' } }) };
        }
        throw new Error('Unexpected fetch: ' + url);
    },
});
const run = code => vm.runInContext(code, context);
run(fs.readFileSync('bot/webapp/static/js/flashcards.js', 'utf8').replace(/init\(\);\s*$/, ''));
run(fs.readFileSync('bot/webapp/static/js/flashcards_voice.js', 'utf8'));
// Deterministic entry and authoritative waiting queue; actual answer submission remains intact.
run(`startGlobalStudySession = async function() {
    state.studyMode='global'; state.dailySessionId='daily'; state.currentCardIndex=0;
    state.currentCards=[{_id:'card',attempt:1,front:'das Haus',back:'дом'}];
    state.dashboard={calendar_mode:true,session_state:'ready'};
}; renderDashboard=()=>{}; renderStudyCard=()=>{};
renderGlobalSession=()=>{};`);

async function reset() {
    run('window.flashcardsVoice.stop()');
    requests = []; reviews = []; callbacks.clear(); failCheck = false; failReview = false;
    failPlayback = false; failAnswerPlayback = false;
    pauseThinking = false; pauseCue = false;
    pauseResultCue = false; failResultCue = false;
    microphoneRequests = 0;
    assert.equal(activeTracks, 0);
    assert.equal(blobs.size, 0, 'Audio URLs must be released on stop');
}
async function main() {
    await docEvents.get('DOMContentLoaded')();
    transcript = 'дом';
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 1);
    assert.equal(reviews[0].result, 'know');
    assert.equal(microphoneRequests, 1, 'Permission must be requested only once during a session');
    assert.deepEqual(requests, ['question', 'playback-ended', 'cue', 'playback-ended', 'check', 'feedback-know', 'playback-ended', 'review']);
    assert.equal(element('voice-answer').textContent, '');

    await reset(); transcript = 'улица';
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 1);
    assert.equal(reviews[0].result, 'dontknow');
    assert.equal(microphoneRequests, 1);
    assert.deepEqual(requests, ['question', 'playback-ended', 'cue', 'playback-ended', 'check', 'feedback-dontknow', 'playback-ended', 'answer', 'playback-ended', 'review']);

    await reset(); failPlayback = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0, 'Failed playback must not advance the card');
    assert.equal(run('window.flashcardsVoice.paused'), true);
    assertMuted();
    assert.match(element('voice-status').textContent, /звук/);
    failPlayback = false;
    await handlers.get('voice-pause:click')();
    assert.equal(reviews.length, 1, 'Resume must retry the interrupted voice cycle');
    assert.equal(microphoneRequests, 1, 'Resume must reuse the granted stream');

    await reset(); transcript = 'улица'; failAnswerPlayback = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0, 'Wrong answer must not advance before audible feedback ends');
    assert.equal(run('window.flashcardsVoice.pending.feedbackDone'), false);
    failAnswerPlayback = false;
    await handlers.get('voice-pause:click')();
    assert.equal(reviews.length, 1);
    assert.equal(requests.filter(v => v === 'check').length, 1);
    assert.equal(requests.filter(v => v === 'answer').length, 2);
    assert.equal(requests.filter(v => v === 'feedback-dontknow').length, 1, 'Completed feedback must not repeat on speech retry');

    await reset(); transcript = 'дом'; failResultCue = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0, 'Failed result sound must not advance silently');
    failResultCue = false;
    await handlers.get('voice-pause:click')();
    assert.equal(reviews.length, 1);
    assert.equal(requests.filter(v => v === 'check').length, 1);
    assert.equal(requests.filter(v => v === 'feedback-know').length, 2);
    assert.equal(microphoneRequests, 1);

    await reset(); transcript = 'улица'; pauseResultCue = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0);
    assert.equal(requests.includes('answer'), false, 'Cancelled result sound must stop the feedback chain');
    pauseResultCue = false;
    await handlers.get('voice-pause:click')();
    assert.equal(reviews.length, 1);
    assert.equal(requests.filter(v => v === 'check').length, 1);

    await reset(); pauseThinking = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0);
    assert.equal(requests.includes('cue'), false, 'Pause during thinking must cancel the cue');
    assert.equal(requests.includes('check'), false);
    assertMuted();

    await reset(); pauseCue = true;
    await handlers.get('voice-start:click')();
    assert.equal(requests.includes('cue'), true);
    assert.equal(requests.includes('check'), false, 'Pause during cue must not begin recording');
    assert.equal(reviews.length, 0);
    assertMuted();

    await reset(); failCheck = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 0);
    assert.equal(run('window.flashcardsVoice.paused'), true);
    assert.equal(callbacks.size, 0);

    await reset(); transcript = 'улица'; failReview = true;
    await handlers.get('voice-start:click')();
    assert.equal(reviews.length, 1);
    assert.equal(run('window.flashcardsVoice.pending.feedbackDone'), true);
    failReview = false;
    await handlers.get('voice-pause:click')();
    assert.equal(reviews.length, 2);
    assert.deepEqual(reviews[0], reviews[1]);
    assert.equal(requests.filter(v => v === 'check').length, 1);
    assert.equal(requests.filter(v => v === 'answer').length, 1);
    assert.equal(requests.filter(v => v === 'feedback-dontknow').length, 1, 'Save retry must not repeat completed feedback');

    await reset(); transcript = 'дом';
    const pending = handlers.get('voice-start:click')();
    // Cancel during asynchronous question playback, before any recording/assessment.
    await new Promise(resolve => setImmediate(resolve));
    run('window.flashcardsVoice.pause()');
    await pending;
    assert.equal(reviews.length, 0);
    assert.equal(run('window.flashcardsVoice.busy'), false);
    assert.ok(stoppedTracks > 0);
    assert.equal(callbacks.size, 0);
    run('window.flashcardsVoice.stop()');
    assert.equal(activeTracks, 0, 'Leaving the session must release the microphone');
    console.log('Voice UI: one microphone permission per session, muted playback, error retry, thinking/cue cancellation and cleanup passed');
}
main().catch(error => { console.error(error); process.exitCode = 1; });
