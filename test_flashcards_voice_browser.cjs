// Optional browser smoke test: real Web Audio/MediaRecorder, synthetic mic, mocked providers.
// Requires Playwright, a browser, FFmpeg and the project's Python dependencies.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const cp = require('node:child_process');
const assert = require('node:assert/strict');
const option = (name, fallback) => {
    const index = process.argv.indexOf(name);
    return index < 0 ? fallback : process.argv[index + 1];
};
const { chromium } = require(option('--playwright', 'playwright'));

(async () => {
    const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'flashcards-voice-'));
    let browser;
    try {
        const wav = path.join(scratch, 'mic.wav'), mp3 = path.join(scratch, 'question.mp3');
        cp.execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2',
            '-af', 'apad', '-t', '25', wav]);
        cp.execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=600:duration=0.3', mp3]);
        const audio = fs.readFileSync(mp3);
        browser = await chromium.launch({ channel: option('--channel', undefined), headless: true,
            args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
                `--use-file-for-fake-audio-capture=${wav}`] });
        const page = await browser.newPage({ viewport: { width: 360, height: 640 } });
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        let reviews = 0, recordedBytes = 0, audioDuration = null;
        await page.addInitScript(() => {
            const noop = () => {};
            window.Telegram = { WebApp: { ready: noop, expand: noop, setHeaderColor: noop,
                setBackgroundColor: noop, initData: 'test', showAlert: noop,
                HapticFeedback: { notificationOccurred: noop, impactOccurred: noop } } };
            window.gsap = { set: noop, from: noop, to: noop, fromTo: noop, killTweensOf: noop };
        });
        const dashboard = { calendar_mode: true, learning_version: 3, phase: 'learning',
            learning_total: 1, learning_completed: 0, review_total: 0, review_completed: 0,
            session_state: 'ready', total_cards: 1, completed_cards: 0, answered_attempts: 0, remaining_cards: 1 };
        const card = { _id: 'card', attempt: 1, front: 'das Haus', back: 'дом', set_name: 'Тест',
            requires_learning: true, success_streak: 0 };
        const html = fs.readFileSync('bot/webapp/templates/flashcards.html', 'utf8')
            .replace(/<script[\s\S]*?<\/script>/g, '').replace(/<link[^>]*>/g, '')
            .replace('</body>', `<script>${fs.readFileSync('bot/webapp/static/js/flashcards.js', 'utf8')}</script>` +
                `<script>${fs.readFileSync('bot/webapp/static/js/flashcards_voice.js', 'utf8')}</script></body>`);
        await page.route('**/*', async route => {
            const url = new URL(route.request().url());
            let body = {};
            if (url.pathname === '/flashcards') return route.fulfill({ contentType: 'text/html', body: html });
            if (url.pathname.endsWith('/voice/status')) body = { available: true };
            else if (url.pathname.endsWith('/user/lang')) body = { lang: 'ru' };
            else if (url.pathname.endsWith('/sets')) body = { sets: [] };
            else if (url.pathname.endsWith('/dashboard')) body = dashboard;
            else if (url.pathname.endsWith('/session')) body = { session_id: 'daily', cards: [card], dashboard };
            else if (url.pathname.endsWith('/voice/speech')) {
                return route.fulfill({ contentType: 'audio/mpeg', body: audio });
            } else if (url.pathname.endsWith('/voice/check')) {
                const data = route.request().postDataBuffer();
                const start = data.indexOf(Buffer.from('\r\n\r\n'), data.indexOf(Buffer.from('filename='))) + 4;
                const end = data.lastIndexOf(Buffer.from('\r\n--'));
                const file = path.join(scratch, 'captured.webm');
                fs.writeFileSync(file, data.subarray(start, end));
                recordedBytes = end - start;
                audioDuration = Number(cp.execFileSync(option('--python', 'python'), ['-c',
                    'import sys;from pathlib import Path;from bot.services.flashcards_voice_service import audio_duration;' +
                    "print(audio_duration(Path(sys.argv[1]).read_bytes(),'webm'))", file], { encoding: 'utf8' }).trim());
                body = { transcript: 'дом', result: 'know', answer: 'дом' };
            } else if (url.pathname.endsWith('/session/review')) {
                reviews++;
                body = { session_id: 'daily', cards: [], dashboard: { ...dashboard,
                    session_state: 'complete', remaining_cards: 0, session_correct: 1 } };
            }
            return route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) });
        });
        await page.goto('https://voice.test/flashcards');
        await page.addStyleTag({ content: fs.readFileSync('bot/webapp/static/css/flashcards.css', 'utf8') });
        assert.deepEqual(errors, []);
        await page.click('#start-voice-study', { timeout: 5000 });
        await page.click('#voice-start');
        await page.waitForFunction(() => window.flashcardsVoice.active ||
            document.getElementById('voice-setup-error').textContent, {}, { timeout: 5000 });
        assert.equal(await page.locator('#voice-setup-error').textContent(), '');
        await page.waitForFunction(() => !window.flashcardsVoice.active, {}, { timeout: 15000 });
        assert.equal(reviews, 1);
        assert.ok(recordedBytes > 0);
        assert.ok(audioDuration > 0 && audioDuration <= 20.5);
        assert.deepEqual(errors, []);
        console.log('Voice browser: real recording, silence detection, MP3 playback, server audio validation and save passed');
    } finally {
        if (browser) await browser.close();
        // Delete only known generated scratch files, within this newly created directory.
        for (const name of ['mic.wav', 'question.mp3', 'captured.webm']) {
            const file = path.join(scratch, name);
            if (fs.existsSync(file)) fs.unlinkSync(file);
        }
        fs.rmdirSync(scratch);
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
