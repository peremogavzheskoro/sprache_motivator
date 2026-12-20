// Sounds of the Stylistics Mini App. They are synthesised, so there is nothing to download and no delay after a tap.
const SOUND_KEY = 'stylistics-muted';
// A run of right answers climbs this scale (in semitones), so every next one sounds brighter.
const STREAK_STEPS = [0, 2, 4, 7, 9, 12];
const pitch = semitones => 523.25 * 2 ** (semitones / 12);

// A small bell: the overtones fade faster than the note itself.
function bell(audio, out, at, semitones, volume, length) {
    [[1, 1, 1], [2, .35, .6], [3, .16, .4], [5.4, .05, .15]].forEach(([ratio, level, share]) => {
        const voice = audio.createOscillator();
        const gain = audio.createGain();
        const end = at + length * share;
        voice.frequency.value = pitch(semitones) * ratio;
        gain.gain.setValueAtTime(0, at);
        gain.gain.linearRampToValueAtTime(volume * level, at + .005);
        gain.gain.exponentialRampToValueAtTime(.0001, end);
        voice.connect(gain).connect(out);
        voice.start(at);
        voice.stop(end);
    });
}

// A round note that slides from one pitch to another.
function slide(audio, out, at, from, to, volume, length, type) {
    const voice = audio.createOscillator();
    const gain = audio.createGain();
    voice.type = type;
    voice.frequency.setValueAtTime(from, at);
    voice.frequency.exponentialRampToValueAtTime(to, at + length);
    gain.gain.setValueAtTime(0, at);
    gain.gain.linearRampToValueAtTime(volume, at + .01);
    gain.gain.exponentialRampToValueAtTime(.0001, at + length);
    voice.connect(gain).connect(out);
    voice.start(at);
    voice.stop(at + length);
}

const SOUNDS = {
    pick(audio, out, at, index = 0) {
        slide(audio, out, at, 420 * 1.12 ** index, 760 * 1.12 ** index, .22, .09, 'sine');
    },
    right(audio, out, at, streak = 1) {
        const step = STREAK_STEPS[Math.min(Math.max(streak, 1), STREAK_STEPS.length) - 1];
        bell(audio, out, at, step + 7, .34, .3);
        bell(audio, out, at + .085, step + 12, .36, .4);
        bell(audio, out, at + .17, step + 16, .42, .95);
        if (streak >= 3) {
            bell(audio, out, at + .27, step + 19, .2, .6);
            bell(audio, out, at + .34, step + 24, .16, .8);
        }
    },
    // Soft on purpose: a mistake should not feel like a punishment.
    wrong(audio, out, at) {
        slide(audio, out, at, 340, 311, .5, .2, 'triangle');
        slide(audio, out, at + .15, 247, 208, .6, .38, 'triangle');
    },
    finish(audio, out, at, perfect = false) {
        [0, 4, 7, 12].forEach((note, i) => bell(audio, out, at + i * .1, note, .32, .45));
        [7, 12, 16].forEach(note => bell(audio, out, at + .46, note, .26, 1.3));
        if (perfect) [19, 21, 24, 28].forEach((note, i) => bell(audio, out, at + .66 + i * .075, note, .15, .7));
    },
};

const sound = {
    audio: null,
    out: null,
    muted: false,

    play(name, value) {
        if (this.muted) return;
        try {
            if (!this.audio) {
                const AudioContext = window.AudioContext || window.webkitAudioContext;
                if (!AudioContext) return;
                this.audio = new AudioContext({ latencyHint: 'interactive' });
                this.out = this.audio.createDynamicsCompressor();
                this.out.connect(this.audio.destination);
            }
            const start = () => SOUNDS[name](this.audio, this.out, this.audio.currentTime + .01, value);
            if (this.audio.state === 'running') {
                start();
                return;
            }
            // A phone pauses the audio after a call or a locked screen; a sound that comes too late is skipped.
            const asked = performance.now();
            this.audio.resume()
                .then(() => { if (!this.muted && performance.now() - asked < 400) start(); })
                .catch(error => console.warn('Sound is not available:', error));
        } catch (error) {
            console.warn('Sound is not available:', error);
        }
    },

    setMuted(muted) {
        this.muted = muted;
        try { localStorage.setItem(SOUND_KEY, muted ? '1' : ''); } catch (error) { console.warn('Sound choice is not saved:', error); }
    },
};
try { sound.muted = localStorage.getItem(SOUND_KEY) === '1'; } catch (error) { console.warn('Sound choice is not available:', error); }
