// Voice is an optional controller for the existing daily session, not a separate learning queue.
Object.assign(TEXTS.ru, {
    voiceTitle: 'Голосовое обучение', voiceGerman: 'На какой стороне немецкий текст?',
    voiceDirection: 'Какую сторону озвучивать?', voiceFront: 'Лицевая сторона', voiceBack: 'Обратная сторона',
    voiceDisclosure: 'После карточки — 2 секунды на обдумывание и звуковой сигнал. После сигнала скажите перевод. Синтезированный голос; запись ответа отправляется в Groq для распознавания.',
    voiceStart: 'Начать', voiceSpeak: 'Озвучиваю…', voiceListen: 'Слушаю перевод…', voiceCheck: 'Проверяю…',
    voiceCorrect: 'Верно!', voiceIncorrect: 'Правильный ответ:', voiceRepeat: 'Повторить', voiceUnknown: 'Не знаю',
    voicePause: 'Пауза', voiceResume: 'Продолжить', voicePaused: 'На паузе', voiceSilence: 'Не услышал ответ. Нажмите «Продолжить».',
    voiceError: 'Не удалось обработать звук. Прогресс не изменён. Попробуйте ещё раз.',
    voiceUnsupported: 'Голосовой режим недоступен в этом браузере. Используйте обычное обучение.',
    voicePermission: 'Нет доступа к микрофону. Разрешите его в настройках и попробуйте снова.',
    voiceLimit: 'Достигнут лимит голосового режима. Можно продолжить обычное обучение.',
    voiceSessionChanged: 'Очередь обновилась. Нажмите «Продолжить».', voiceHeard: 'Ваш ответ: ',
    voiceWaiting: 'Ждём следующую карточку…', voiceSave: 'Сохраняю результат…',
    voicePlayback: 'Не удалось включить звук. Нажмите «Продолжить», чтобы повторить озвучку.',
    voiceThink: 'Подумайте… После сигнала скажите перевод.',
});
Object.assign(TEXTS.uk, {
    voiceTitle: 'Голосове навчання', voiceGerman: 'На якому боці німецький текст?',
    voiceDirection: 'Який бік озвучувати?', voiceFront: 'Лицьовий бік', voiceBack: 'Зворотний бік',
    voiceDisclosure: 'Після картки — 2 секунди на обдумування та звуковий сигнал. Після сигналу скажіть переклад. Синтезований голос; запис відповіді надсилається в Groq для розпізнавання.',
    voiceStart: 'Почати', voiceSpeak: 'Озвучую…', voiceListen: 'Слухаю переклад…', voiceCheck: 'Перевіряю…',
    voiceCorrect: 'Правильно!', voiceIncorrect: 'Правильна відповідь:', voiceRepeat: 'Повторити', voiceUnknown: 'Не знаю',
    voicePause: 'Пауза', voiceResume: 'Продовжити', voicePaused: 'На паузі', voiceSilence: 'Не почув відповідь. Натисніть «Продовжити».',
    voiceError: 'Не вдалося обробити звук. Прогрес не змінено. Спробуйте ще раз.',
    voiceUnsupported: 'Голосовий режим недоступний у цьому браузері. Скористайтеся звичайним навчанням.',
    voicePermission: 'Немає доступу до мікрофона. Дозвольте його в налаштуваннях і спробуйте знову.',
    voiceLimit: 'Досягнуто ліміту голосового режиму. Можна продовжити звичайне навчання.',
    voiceSessionChanged: 'Черга оновилася. Натисніть «Продовжити».', voiceHeard: 'Ваша відповідь: ',
    voiceWaiting: 'Чекаємо наступну картку…', voiceSave: 'Зберігаю результат…',
    voicePlayback: 'Не вдалося увімкнути звук. Натисніть «Продовжити», щоб повторити озвучення.',
    voiceThink: 'Подумайте… Після сигналу скажіть переклад.',
});

(() => {
    const el = id => document.getElementById(id);
    const voice = {
        active: false, busy: false, paused: true, generation: 0, pending: null, acquiring: false, starting: false,
        context: null, stream: null, controller: null, player: null, recordingDone: null,
        questionSide: 'front', germanSide: 'front',
    };
    window.flashcardsVoice = voice;
    const cancelled = () => new DOMException('Cancelled', 'AbortError');
    const identity = () => {
        const card = state.currentCards[state.currentCardIndex];
        return card ? { card_id: card._id, attempt: card.attempt, session_id: state.dailySessionId,
            question_side: voice.questionSide, german_side: voice.germanSide } : null;
    };
    const sameAttempt = metadata => JSON.stringify(metadata) === JSON.stringify(identity());
    const status = text => { el('voice-status').textContent = text; };
    const controls = () => {
        el('voice-controls').hidden = !voice.active;
        el('study-screen').classList.toggle('voice-study', voice.active);
        el('voice-pause').textContent = t(voice.paused ? 'voiceResume' : 'voicePause');
        el('voice-repeat').disabled = !!voice.pending || state.reviewPending;
        el('voice-unknown').disabled = voice.paused || !!voice.pending || state.reviewPending;
    };
    const message = error => error.status === 429 ? t('voiceLimit') : error.status === 409
        ? t('voiceSessionChanged') : error.name === 'NotAllowedError' ? t('voicePermission') : t('voiceError');

    const audioSession = type => {
        try { if (navigator.audioSession) navigator.audioSession.type = type; } catch (_) {}
    };
    function releaseMicrophone(stream = voice.stream) {
        if (voice.stream === stream) voice.stream = null;
        stream?.getTracks().forEach(track => { track.onended = null; track.stop(); });
    }
    function muteMicrophone(stream = voice.stream) {
        stream?.getAudioTracks().forEach(track => { track.enabled = false; });
    }
    function player() {
        if (!voice.player) {
            voice.player = new Audio();
            voice.player.preload = 'auto';
            voice.player.setAttribute('playsinline', '');
        }
        voice.player.muted = false;
        voice.player.volume = 1;
        return voice.player;
    }
    function recordingContext() {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder || !AudioContext) {
            throw new Error(t('voiceUnsupported'));
        }
        if (!voice.context || voice.context.state === 'closed') voice.context = new AudioContext();
        return voice.context;
    }
    async function unlockPlayback() {
        // Reuse the media element unlocked directly by Start/Resume's user gesture.
        audioSession('playback');
        const audio = player();
        const resumed = recordingContext().resume();
        audio.src = 'data:audio/wav;base64,UklGRnQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YVAAAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgA==';
        try { await Promise.all([resumed, audio.play()]); audio.pause(); }
        catch (_) { throw new Error(t('voicePlayback')); }
    }

    voice.pause = (text = t('voicePaused')) => {
        voice.paused = true;
        ++voice.generation;
        voice.controller?.abort();
        voice.controller = null;
        voice.player?.pause();
        muteMicrophone();
        audioSession('playback');
        voice.busy = false;
        status(text);
        controls();
    };
    voice.stop = () => {
        voice.pause();
        releaseMicrophone();
        voice.active = false;
        voice.pending = null;
        if (voice.context) voice.context.close().catch(() => {});
        voice.context = null;
        controls();
    };

    async function microphone() {
        // Wait for a cancelled recorder before reusing its permission-granted stream.
        await voice.recordingDone;
        recordingContext();
        audioSession('play-and-record');
        await voice.context.resume();
        if (voice.stream?.getAudioTracks().some(track => track.readyState === 'ended')) releaseMicrophone();
        if (!voice.stream) {
            const generation = voice.generation;
            const stream = await navigator.mediaDevices.getUserMedia({ audio: {
                echoCancellation: true, noiseSuppression: true, autoGainControl: true,
            } });
            if (generation !== voice.generation) {
                stream.getTracks().forEach(track => track.stop());
                throw cancelled();
            }
            voice.stream = stream;
            stream.getAudioTracks().forEach(track => {
                track.onended = () => { if (voice.active && !voice.paused) voice.pause(t('voicePermission')); };
            });
        }
        // getUserMedia can interrupt the recording context on mobile browsers.
        await voice.context.resume();
        voice.stream.getAudioTracks().forEach(track => { track.enabled = false; });
    }

    async function request(path, body, signal, multipart = false) {
        const headers = { 'X-Telegram-Init-Data': tg.initData };
        if (!multipart) headers['Content-Type'] = 'application/json';
        const response = await fetch(`${API_BASE}/voice/${path}`, {
            method: 'POST', headers, body: multipart ? body : JSON.stringify(body), signal,
        });
        if (!response.ok) {
            const error = new Error('Voice request failed');
            error.status = response.status;
            throw error;
        }
        return response;
    }

    async function speak(metadata, role, signal) {
        status(t('voiceSpeak'));
        // Keep the granted stream for the session; HTMLAudio handles speaker output.
        muteMicrophone();
        await voice.context.suspend();
        audioSession('playback');
        const response = await request('speech', { ...metadata, role }, signal);
        const blob = await response.blob();
        if (signal.aborted || !sameAttempt(metadata)) throw cancelled();
        await playAudio(blob, signal);
    }

    function playAudio(blob, signal) {
        if (signal.aborted) return Promise.reject(cancelled());
        return new Promise((resolve, reject) => {
            const audio = player();
            const url = URL.createObjectURL(blob);
            let finished = false;
            const finish = error => {
                if (finished) return;
                finished = true;
                clearTimeout(timer);
                signal.removeEventListener('abort', abort);
                audio.onended = null;
                audio.onerror = null;
                audio.pause();
                audio.removeAttribute('src');
                audio.load();
                URL.revokeObjectURL(url);
                error ? reject(error) : resolve();
            };
            const abort = () => finish(cancelled());
            const timer = setTimeout(() => finish(new Error(t('voicePlayback'))), 60000);
            signal.addEventListener('abort', abort, { once: true });
            audio.onended = () => finish(signal.aborted ? cancelled() : null);
            audio.onerror = () => finish(new Error(t('voicePlayback')));
            audio.src = url;
            audio.play().catch(() => finish(new Error(t('voicePlayback'))));
        });
    }

    function thinkingPause(signal) {
        status(t('voiceThink'));
        return new Promise((resolve, reject) => {
            if (signal.aborted) { reject(cancelled()); return; }
            const abort = () => { clearTimeout(timer); reject(cancelled()); };
            const timer = setTimeout(() => {
                signal.removeEventListener('abort', abort);
                resolve();
            }, 2000);
            signal.addEventListener('abort', abort, { once: true });
        });
    }

    function listeningCue(signal) {
        return chime([[523.25, 0, 1], [659.25, 0.16, 0.8]], 0.75, signal);
    }

    async function resultCue(result, signal) {
        muteMicrophone();
        await voice.context.suspend();
        audioSession('playback');
        // Clearly different contours: success rises; an incorrect answer falls gently.
        return result === 'know'
            ? chime([[523.25, 0, 1], [659.25, 0.12, 0.8], [783.99, 0.24, 0.7]], 0.65, signal)
            : chime([[392, 0, 1], [261.63, 0.2, 0.85]], 0.8, signal);
    }

    function chime(notes, duration, signal) {
        // Local PCM tone played by the same unlocked speaker player as speech.
        const rate = 22050, samples = Math.round(rate * duration);
        const data = new ArrayBuffer(44 + samples * 2);
        const wav = new DataView(data);
        const label = (offset, text) => [...text].forEach((c, i) => wav.setUint8(offset + i, c.charCodeAt(0)));
        label(0, 'RIFF'); wav.setUint32(4, 36 + samples * 2, true); label(8, 'WAVE');
        label(12, 'fmt '); wav.setUint32(16, 16, true); wav.setUint16(20, 1, true);
        wav.setUint16(22, 1, true); wav.setUint32(24, rate, true); wav.setUint32(28, rate * 2, true);
        wav.setUint16(32, 2, true); wav.setUint16(34, 16, true);
        label(36, 'data'); wav.setUint32(40, samples * 2, true);
        for (let i = 0; i < samples; i++) {
            const time = i / rate;
            const note = (frequency, offset) => {
                const age = time - offset;
                if (age < 0) return 0;
                const attack = Math.min(1, age / 0.055);
                const tail = Math.min(1, Math.max(0, (duration - time) / 0.14));
                return Math.sin(2 * Math.PI * frequency * age) * attack * Math.exp(-age * 5) * tail;
            };
            const value = notes.reduce((sum, [frequency, offset, gain]) => sum + note(frequency, offset) * gain, 0);
            wav.setInt16(44 + i * 2, Math.round(value * 6500), true);
        }
        return playAudio(new Blob([data], { type: 'audio/wav' }), signal);
    }

    function record(signal) {
        return new Promise((resolve, reject) => {
            const stream = voice.stream;
            const types = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg;codecs=opus'];
            const mime = types.find(type => MediaRecorder.isTypeSupported(type));
            if (!mime) { reject(new Error(t('voiceUnsupported'))); return; }
            const recorder = new MediaRecorder(stream, { mimeType: mime, audioBitsPerSecond: 64000 });
            const input = voice.context.createMediaStreamSource(stream);
            const analyser = voice.context.createAnalyser();
            analyser.fftSize = 1024;
            input.connect(analyser);
            const samples = new Float32Array(analyser.fftSize);
            const chunks = [];
            let resolveStopped;
            voice.recordingDone = new Promise(resolve => { resolveStopped = resolve; });
            const started = Date.now();
            let heard = false, lastSound = started, failure = null, totalBytes = 0;
            const finish = error => {
                failure = error || failure;
                if (recorder.state !== 'inactive') recorder.stop();
            };
            const abort = () => finish(cancelled());
            const timer = setInterval(() => {
                analyser.getFloatTimeDomainData(samples);
                const rms = Math.sqrt(samples.reduce((sum, v) => sum + v * v, 0) / samples.length);
                const now = Date.now();
                if (rms > 0.018) { heard = true; lastSound = now; }
                if (!heard && now - started >= 10000) finish(new Error(t('voiceSilence')));
                else if ((heard && now - lastSound >= 1500) || now - started >= 20000) finish();
            }, 100);
            recorder.ondataavailable = event => {
                if (event.data.size) { chunks.push(event.data); totalBytes += event.data.size; }
                if (totalBytes > 3 * 1024 * 1024) finish(new Error(t('voiceError')));
            };
            recorder.onerror = () => finish(new Error(t('voiceError')));
            recorder.onstop = () => {
                clearInterval(timer);
                signal.removeEventListener('abort', abort);
                input.disconnect(); analyser.disconnect();
                muteMicrophone(stream);
                if (voice.stream === stream) audioSession('playback');
                resolveStopped();
                if (failure || signal.aborted) reject(failure || cancelled());
                else resolve(new Blob(chunks, { type: mime }));
            };
            signal.addEventListener('abort', abort, { once: true });
            stream.getAudioTracks().forEach(track => { track.enabled = true; });
            try { recorder.start(250); }
            catch (error) {
                clearInterval(timer);
                signal.removeEventListener('abort', abort);
                input.disconnect(); analyser.disconnect();
                muteMicrophone(stream);
                if (voice.stream === stream) audioSession('playback');
                resolveStopped();
                reject(error);
                return;
            }
            status(t('voiceListen'));
        });
    }

    async function run() {
        if (!voice.active || voice.paused || voice.busy || state.reviewPending || document.hidden) return;
        const metadata = identity();
        if (!metadata) { status(t('voiceWaiting')); return; }
        voice.busy = true;
        const generation = voice.generation;
        const controller = new AbortController();
        voice.controller = controller;
        let advance = false;
        try {
            if (voice.pending && !sameAttempt(voice.pending.metadata)) voice.pending = null;
            if (!voice.pending) {
                el('voice-transcript').textContent = '';
                el('voice-answer').textContent = '';
                state.studyReversed = voice.questionSide === 'back';
                state.isFlipped = false;
                renderStudyCard();
                await speak(metadata, 'question', controller.signal);
                await thinkingPause(controller.signal);
                if (!sameAttempt(metadata)) throw cancelled();
                await listeningCue(controller.signal);
                await microphone();
                if (controller.signal.aborted || !sameAttempt(metadata)) throw cancelled();
                const audio = await record(controller.signal);
                status(t('voiceCheck'));
                const form = new FormData();
                form.append('metadata', JSON.stringify(metadata));
                form.append('audio', audio, 'answer');
                const response = await request('check', form, controller.signal, true);
                const result = await response.json();
                if (controller.signal.aborted || !sameAttempt(metadata)) throw cancelled();
                voice.pending = { ...result, metadata, feedbackDone: false };
            }
            const pending = voice.pending;
            controls();
            el('voice-transcript').textContent = pending.transcript ? t('voiceHeard') + pending.transcript : '';
            if (pending.result === 'know') status(t('voiceCorrect'));
            if (!pending.resultCueDone) {
                await resultCue(pending.result, controller.signal);
                if (controller.signal.aborted || !sameAttempt(metadata)) throw cancelled();
                pending.resultCueDone = true;
            }
            if (pending.result === 'dontknow') {
                el('voice-answer').textContent = t('voiceIncorrect') + ' ' + pending.answer;
                if (!pending.feedbackDone) await speak(metadata, 'answer', controller.signal);
            } else {
                status(t('voiceCorrect'));
            }
            pending.feedbackDone = true;
            if (controller.signal.aborted || !sameAttempt(metadata)) throw cancelled();
            status(t('voiceSave'));
            const saved = await handleGlobalSessionReview(pending.result);
            if (!saved) throw new Error(t('voiceError'));
            voice.pending = null;
            advance = true;
        } catch (error) {
            if (generation === voice.generation && error.name !== 'AbortError') {
                voice.pause(error.status ? message(error) : (error.message.startsWith('Voice ') ? t('voiceError') : error.message));
                if (error.status === 409) { voice.pending = null; await refreshStudySession(); }
            }
        } finally {
            if (generation === voice.generation) {
                voice.busy = false;
                voice.controller = null;
                controls();
                if (advance) setTimeout(run, 350);
            }
        }
    }
    voice.cardReady = () => { if (voice.active && !voice.paused && !voice.busy) setTimeout(run, 0); };

    async function resume() {
        if (state.reviewPending || voice.acquiring) return;
        voice.acquiring = true;
        const generation = voice.generation;
        try {
            await unlockPlayback();
            if (generation !== voice.generation) return;
            voice.acquiring = false;
            voice.paused = false;
            controls();
            await run();
        } catch (error) {
            if (error.name !== 'AbortError') voice.pause(message(error));
        } finally { voice.acquiring = false; }
    }

    async function start() {
        voice.starting = true;
        const generation = voice.generation;
        el('voice-start').disabled = true;
        el('voice-setup-error').textContent = '';
        try {
            voice.questionSide = el('voice-question-side').value;
            voice.germanSide = el('voice-german-side').value;
            try { localStorage.setItem('flashcardsVoice', JSON.stringify({ questionSide: voice.questionSide, germanSide: voice.germanSide })); } catch (_) {}
            await unlockPlayback();
            if (generation !== voice.generation) return;
            await microphone();
            if (generation !== voice.generation) return;
            muteMicrophone();
            audioSession('playback');
            await startGlobalStudySession();
            if (generation !== voice.generation) return;
            if (state.studyMode !== 'global') { voice.stop(); return; }
            voice.active = true;
            voice.paused = false;
            hideModal('voice-setup-modal');
            controls();
            await run();
        } catch (error) {
            voice.stop();
            el('voice-setup-error').textContent = error.message === t('voicePlayback') ? t('voicePlayback')
                : error.name === 'NotAllowedError' ? t('voicePermission') : t('voiceUnsupported');
        } finally { voice.starting = false; el('voice-start').disabled = false; }
    }

    async function initVoice() {
        try {
            const config = await apiRequest('/voice/status');
            el('start-voice-study').hidden = !config.available;
        } catch (_) { return; }
        const labels = { 'start-voice-study': 'voiceTitle', 'voice-setup-title': 'voiceTitle',
            'voice-german-label': 'voiceGerman', 'voice-direction-label': 'voiceDirection',
            'voice-disclosure': 'voiceDisclosure', 'voice-cancel': 'cancel', 'voice-start': 'voiceStart',
            'voice-repeat': 'voiceRepeat', 'voice-unknown': 'voiceUnknown' };
        const localize = () => {
            for (const [id, key] of Object.entries(labels)) el(id).textContent = t(key);
            for (const id of ['voice-question-side', 'voice-german-side']) {
                el(id).options[0].textContent = t('voiceFront'); el(id).options[1].textContent = t('voiceBack');
            }
        };
        voice.localize = localize;
        localize();
        el('start-voice-study').addEventListener('click', () => {
            localize();
            try {
                const saved = JSON.parse(localStorage.getItem('flashcardsVoice') || '{}');
                for (const [id, field] of [['voice-question-side', 'questionSide'], ['voice-german-side', 'germanSide']]) {
                    if (['front', 'back'].includes(saved[field])) el(id).value = saved[field];
                }
            } catch (_) {}
            el('voice-setup-error').textContent = '';
            showModal('voice-setup-modal');
        });
        el('voice-start').addEventListener('click', start);
        el('voice-cancel').addEventListener('click', () => { voice.stop(); hideModal('voice-setup-modal'); });
        el('voice-pause').addEventListener('click', () => voice.paused ? resume() : voice.pause());
        el('voice-repeat').addEventListener('click', () => { if (!state.reviewPending) { voice.pause(); resume(); } });
        el('voice-unknown').addEventListener('click', () => {
            if (voice.pending || state.reviewPending) return;
            const metadata = identity();
            if (!metadata) return;
            const card = state.currentCards[state.currentCardIndex];
            voice.pause();
            voice.pending = { metadata, result: 'dontknow', transcript: '',
                answer: card[voice.questionSide === 'front' ? 'back' : 'front'], feedbackDone: false };
            resume();
        });
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && (voice.active || voice.starting)) voice.pause();
        });
        window.addEventListener('pagehide', () => { if (voice.active) voice.pause(); });
    }
    document.addEventListener('DOMContentLoaded', initVoice);
})();
