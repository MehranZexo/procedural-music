"""
pmusic.py — Procedural Music (single-file library + CLI)

یک سیستم موسیقی پروسیجرال با الهام از kkrieger:
به‌جای ذخیره کردن فایل صوتی بزرگ، «دستور پخت» (seed + style) را
ذخیره می‌کنیم و موسیقی را در لحظه می‌سازیم.

=== استفاده در بازی ===

    from pmusic import GameMusic

    music = GameMusic()
    music.preload("menu",    seed=1,  style="ambient",    length_bars=8)
    music.preload("battle",  seed=2,  style="electronic", length_bars=16)

    music.play("menu", volume=0.6)
    music.play("battle", volume=0.8, fade_in=0.3)
    music.pause()
    music.resume()
    music.set_volume(0.5)
    music.stop()

=== CLI ===

    python pmusic.py create --seed 42 --style electronic -o song.mzexo
    python pmusic.py play   song.mzexo --wav out.wav
    python pmusic.py render song.mzexo -o out.wav
    python pmusic.py info   song.mzexo
    python pmusic.py list-styles
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import random
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

# ============================================================================
#  وابستگی‌های اختیاری
# ============================================================================

try:
    import sounddevice as sd

    _HAS_SD = True
except Exception:
    sd = None
    _HAS_SD = False

try:
    import soundfile as sf

    _HAS_SF = True
except Exception:
    sf = None
    _HAS_SF = False

try:
    from scipy import signal as _sp_signal

    _HAS_SCIPY = True
except Exception:
    _sp_signal = None
    _HAS_SCIPY = False

try:
    import pretty_midi

    _HAS_PM = True
except Exception:
    pretty_midi = None
    _HAS_PM = False


# ============================================================================
#  ثابت‌ها
# ============================================================================

SAMPLE_RATE = 44100
MZEXO_VERSION = 1
MZEXO_MAGIC = b"MZX1"
_LEGACY_MAGIC = b"PMZ1"  # سازگاری با فایل‌های قدیمی .pmz


__all__ = [
    "MZEXO_MAGIC",
    "MZEXO_VERSION",
    "PROGRESSIONS",
    "SAMPLE_RATE",
    "SCALES",
    "STYLES",
    "GameMusic",
    "Instrument",
    "MZEXOFile",
    "MusicTrack",
    "Note",
    "ProceduralGenerator",
    "Score",
    "Section",
    "Timbre",
    "from_score",
    "from_score_embedded",
    "generate_score",
    "play_audio",
    "render_as_int16",
    "render_score",
    "render_score_loopable",
    "render_to_array",
    "save_wav",
    "score_to_midi",
]


# ============================================================================
#  گام‌ها و پیشرفت آکورد
# ============================================================================

MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
DORIAN = [0, 2, 3, 5, 7, 9, 10]
PENTA_MAJOR = [0, 2, 4, 7, 9]
PENTA_MINOR = [0, 3, 5, 7, 10]

SCALES = {
    "major": MAJOR,
    "minor": MINOR,
    "dorian": DORIAN,
    "pentatonic_major": PENTA_MAJOR,
    "pentatonic_minor": PENTA_MINOR,
}

PROGRESSIONS = {
    "major": [[0, 4, 5, 3], [0, 5, 3, 4], [0, 3, 4, 0], [5, 3, 0, 4]],
    "minor": [[0, 5, 6, 4], [0, 3, 5, 4], [0, 5, 3, 4], [0, 6, 5, 4]],
    "dorian": [[0, 3, 0, 6], [0, 6, 3, 4]],
    "pentatonic_major": [[0, 3, 1, 2]],
    "pentatonic_minor": [[0, 2, 3, 1]],
}

STYLES: dict[str, dict] = {
    "electronic": {
        "tempo_range": (110, 140),
        "scales": ["minor", "dorian"],
        "instruments": [
            (
                "bass",
                "saw",
                {
                    "attack": 0.005,
                    "release": 0.08,
                    "volume": 0.75,
                    "filter_cutoff_hz": 800,
                    "filter_q": 1.5,
                },
            ),
            (
                "pad",
                "saw",
                {
                    "attack": 0.4,
                    "release": 0.8,
                    "volume": 0.35,
                    "detune_cents": 8,
                    "filter_cutoff_hz": 2000,
                },
            ),
            (
                "lead",
                "fm",
                {
                    "attack": 0.01,
                    "release": 0.2,
                    "volume": 0.5,
                    "fm_ratio": 2.0,
                    "fm_index": 1.0,
                    "vibrato_hz": 5.5,
                    "vibrato_depth": 15.0,
                },
            ),
            (
                "pluck",
                "triangle",
                {
                    "attack": 0.005,
                    "decay": 0.08,
                    "sustain": 0.2,
                    "release": 0.1,
                    "volume": 0.5,
                    "filter_cutoff_hz": 4000,
                },
            ),
        ],
        "structure": ["intro", "A", "B", "A"],
    },
    "ambient": {
        "tempo_range": (70, 95),
        "scales": ["major", "dorian", "pentatonic_major"],
        "instruments": [
            ("bass", "sine", {"attack": 0.1, "release": 0.6, "volume": 0.6}),
            (
                "pad",
                "triangle",
                {
                    "attack": 1.0,
                    "release": 1.5,
                    "volume": 0.4,
                    "detune_cents": 5,
                    "filter_cutoff_hz": 2500,
                },
            ),
            (
                "lead",
                "sine",
                {
                    "attack": 0.005,
                    "decay": 0.4,
                    "sustain": 0.05,
                    "release": 1.0,
                    "volume": 0.4,
                    "vibrato_hz": 4.5,
                    "vibrato_depth": 20.0,
                },
            ),
            (
                "pluck",
                "triangle",
                {
                    "attack": 0.01,
                    "decay": 0.2,
                    "sustain": 0.1,
                    "release": 0.5,
                    "volume": 0.35,
                    "filter_cutoff_hz": 3000,
                },
            ),
        ],
        "structure": ["intro", "A", "B", "A", "outro"],
    },
    "chiptune": {
        "tempo_range": (130, 180),
        "scales": ["major", "minor"],
        "instruments": [
            (
                "bass",
                "square",
                {
                    "attack": 0.001,
                    "release": 0.05,
                    "volume": 0.7,
                    "filter_cutoff_hz": 1200,
                },
            ),
            (
                "lead",
                "square",
                {
                    "attack": 0.001,
                    "release": 0.05,
                    "volume": 0.6,
                    "vibrato_hz": 6.0,
                    "vibrato_depth": 25.0,
                },
            ),
            ("pluck", "square", {"attack": 0.001, "release": 0.05, "volume": 0.4}),
            (
                "noise",
                "noise",
                {
                    "attack": 0.001,
                    "decay": 0.02,
                    "sustain": 0.0,
                    "release": 0.02,
                    "volume": 0.3,
                },
            ),
        ],
        "structure": ["A", "B", "A"],
    },
}


# ============================================================================
#  ساختار دادهٔ Score
# ============================================================================


@dataclass
class Timbre:
    """دستور پخت رنگ صدا — جایگزین سمپل‌های سنگین."""

    name: str = "sine"  # sine, saw, square, triangle, fm, noise
    attack: float = 0.01
    decay: float = 0.1
    sustain: float = 0.7
    release: float = 0.2
    volume: float = 0.6
    detune_cents: float = 0.0
    filter_cutoff_hz: float | None = None
    vibrato_hz: float = 0.0
    vibrato_depth: float = 0.0
    harmonics: list[float] = field(default_factory=list)
    fm_ratio: float = 2.0
    fm_index: float = 0.0
    filter_q: float = 0.7


@dataclass
class Instrument:
    name: str
    channel: int
    timbre: Timbre = field(default_factory=Timbre)
    pan: float = 0.0


@dataclass
class Note:
    pitch: int
    start: float
    duration: float
    velocity: int = 90
    instrument_id: int = 0


@dataclass
class Section:
    name: str
    start: float
    duration: float
    mood: str = ""


@dataclass
class Score:
    title: str = "untitled"
    tempo_bpm: float = 120.0
    key_root: int = 0
    key_scale: str = "major"
    seed: int = 0
    duration: float = 0.0
    instruments: list[Instrument] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)
    master_volume: float = 0.8
    reverb_mix: float = 0.15

    def add_note(self, *args, **kwargs) -> Note:
        n = Note(*args, **kwargs)
        self.notes.append(n)
        return n

    def add_instrument(self, inst: Instrument) -> int:
        self.instruments.append(inst)
        return len(self.instruments) - 1

    def recompute_duration(self) -> float:
        if not self.notes:
            self.duration = 0.0
            return 0.0
        self.duration = max(n.start + n.duration for n in self.notes)
        return self.duration

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Score":
        instruments = [
            Instrument(
                name=i["name"],
                channel=i["channel"],
                timbre=Timbre(**i["timbre"]),
                pan=i.get("pan", 0.0),
            )
            for i in data.get("instruments", [])
        ]
        notes = [Note(**n) for n in data.get("notes", [])]
        sections = [Section(**s) for s in data.get("sections", [])]
        return cls(
            title=data.get("title", "untitled"),
            tempo_bpm=data.get("tempo_bpm", 120.0),
            key_root=data.get("key_root", 0),
            key_scale=data.get("key_scale", "major"),
            seed=data.get("seed", 0),
            duration=data.get("duration", 0.0),
            instruments=instruments,
            notes=notes,
            sections=sections,
            master_volume=data.get("master_volume", 0.8),
            reverb_mix=data.get("reverb_mix", 0.15),
        )

    @classmethod
    def from_json(cls, text: str) -> "Score":
        return cls.from_dict(json.loads(text))

    def fingerprint(self) -> str:
        canonical = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha1(canonical.encode("utf-8")).hexdigest()


# ============================================================================
#  توابع کمکی گام
# ============================================================================


def degree_to_pitch(root: int, scale: list[int], degree: int, octave: int) -> int:
    n = len(scale)
    base_oct = degree // n
    idx = degree % n
    base_midi = 12 * (octave + 1) + root
    return base_midi + 12 * base_oct + scale[idx]


def triad_pitches(root: int, scale: list[int], degree: int, octave: int) -> list[int]:
    return [
        degree_to_pitch(root, scale, degree, octave),
        degree_to_pitch(root, scale, degree + 2, octave),
        degree_to_pitch(root, scale, degree + 4, octave),
    ]


def snap_to_scale(pitch: int, root: int, scale: list[int]) -> int:
    pc = (pitch - root) % 12
    if pc in scale:
        return pitch
    best_delta = None
    for s in scale:
        delta = s - pc
        if delta > 6:
            delta -= 12
        elif delta < -6:
            delta += 12
        if best_delta is None or abs(delta) < abs(best_delta):
            best_delta = delta
    return pitch + (best_delta or 0)


# ============================================================================
#  مولد پروسیجرال
# ============================================================================


class ProceduralGenerator:
    def __init__(
        self,
        seed: int,
        style: str = "electronic",
        length_bars: int = 16,
        beats_per_bar: int = 4,
    ):
        if style not in STYLES:
            raise ValueError(f"Unknown style: {style}. Choose from {list(STYLES)}")
        self.seed = seed
        self.style = style
        self.length_bars = length_bars
        self.beats_per_bar = beats_per_bar
        self.style_cfg = STYLES[style]
        self.rng = random.Random(seed)
        self.score = Score(title=f"{style}-{seed}", seed=seed)
        self.beat_dur = 0.0
        self.bar_dur = 0.0

    def generate(self) -> Score:
        self._setup_global()
        self._create_instruments()
        self._arrange()
        self.score.recompute_duration()
        return self.score

    def _setup_global(self):
        lo, hi = self.style_cfg["tempo_range"]
        self.score.tempo_bpm = self.rng.uniform(lo, hi)
        self.beat_dur = 60.0 / self.score.tempo_bpm
        self.bar_dur = self.beat_dur * self.beats_per_bar

        self.score.key_root = self.rng.randint(0, 11)
        self.scale_name = self.rng.choice(self.style_cfg["scales"])
        self.score.key_scale = self.scale_name
        self.scale = SCALES[self.scale_name]

        progs = PROGRESSIONS.get(self.scale_name) or PROGRESSIONS["major"]
        self.progression = list(self.rng.choice(progs))
        if self.rng.random() < 0.3:
            k = self.rng.randint(1, len(self.progression) - 1)
            self.progression = self.progression[k:] + self.progression[:k]

    def _create_instruments(self):
        for name, timbre_name, params in self.style_cfg["instruments"]:
            timbre = Timbre(name=timbre_name, **params)
            self.score.add_instrument(
                Instrument(name=name, channel=0, timbre=timbre, pan=0.0)
            )
        for i, inst in enumerate(self.score.instruments):
            inst.channel = i % 16

    def _inst_id(self, name: str) -> int | None:
        for i, inst in enumerate(self.score.instruments):
            if inst.name == name:
                return i
        return None

    def _arrange(self):
        structure = self.style_cfg["structure"]
        n = len(structure)
        base, rem = divmod(self.length_bars, n)
        bars_per_section = [base + (1 if i < rem else 0) for i in range(n)]

        bar_cursor = 0
        for sec_name, sec_bars in zip(structure, bars_per_section):
            if sec_bars == 0:
                continue
            start = bar_cursor * self.bar_dur
            dur = sec_bars * self.bar_dur
            self.score.sections.append(
                Section(name=sec_name, start=start, duration=dur, mood=sec_name)
            )
            self._generate_section(sec_name, bar_cursor, sec_bars)
            bar_cursor += sec_bars

    def _section_config(self, sec_name: str) -> dict:
        cfg = {
            "bass": True,
            "pad": True,
            "lead": True,
            "pluck": True,
            "drums": False,
            "lead_density": 0.5,
        }
        if sec_name == "intro":
            cfg.update(lead=False, pluck=True, drums=False)
        elif sec_name == "outro":
            cfg.update(lead=False, pluck=False, drums=False)
        elif sec_name == "B":
            cfg.update(drums=True, lead_density=0.6)
        elif sec_name == "A":
            cfg.update(drums=True, lead_density=0.5)
        return cfg

    def _generate_section(self, sec_name: str, start_bar: int, n_bars: int):
        cfg = self._section_config(sec_name)
        for bar_idx in range(n_bars):
            global_bar = start_bar + bar_idx
            chord_degree = self.progression[global_bar % len(self.progression)]
            if cfg["bass"]:
                self._gen_bass(global_bar, chord_degree)
            if cfg["pad"]:
                self._gen_pad(global_bar, chord_degree)
            if cfg["lead"]:
                self._gen_lead(global_bar, chord_degree, cfg["lead_density"])
            if cfg["pluck"]:
                self._gen_pluck(global_bar, chord_degree)
            if cfg["drums"]:
                self._gen_drums(global_bar)

    def _gen_bass(self, bar: int, chord_degree: int):
        inst_id = self._inst_id("bass")
        if inst_id is None:
            return
        octave = 2
        root_pitch = degree_to_pitch(
            self.score.key_root, self.scale, chord_degree, octave
        )
        patterns = [[0, 2], [0, 1.5, 2, 3.5], [0, 1, 2, 3], [0, 2.5]]
        pattern = self.rng.choice(patterns)
        for b in pattern:
            start = (bar * self.beats_per_bar + b) * self.beat_dur
            dur = self.beat_dur * 0.9
            pitch = root_pitch
            r = self.rng.random()
            if r < 0.15:
                pitch = degree_to_pitch(
                    self.score.key_root, self.scale, chord_degree + 4, octave
                )
            elif r < 0.25:
                pitch = root_pitch + 12
            self.score.add_note(
                pitch=pitch,
                start=start,
                duration=dur,
                velocity=self.rng.randint(70, 95),
                instrument_id=inst_id,
            )

    def _gen_pad(self, bar: int, chord_degree: int):
        inst_id = self._inst_id("pad")
        if inst_id is None:
            return
        triad = triad_pitches(self.score.key_root, self.scale, chord_degree, octave=3)
        start = bar * self.bar_dur
        dur = self.bar_dur * 0.95
        for p in triad:
            self.score.add_note(
                pitch=p,
                start=start,
                duration=dur,
                velocity=self.rng.randint(50, 70),
                instrument_id=inst_id,
            )

    def _gen_lead(self, bar: int, chord_degree: int, density: float):
        inst_id = self._inst_id("lead")
        if inst_id is None:
            return
        chord_pitches = triad_pitches(
            self.score.key_root, self.scale, chord_degree, octave=4
        )
        n_slots = self.beats_per_bar * 2
        n_notes = max(2, int(n_slots * density))
        positions = sorted(self.rng.sample(range(n_slots), n_notes))
        current_pitch = self.rng.choice(chord_pitches)

        for i, pos in enumerate(positions):
            next_pos = positions[i + 1] if i + 1 < len(positions) else n_slots
            dur = (next_pos - pos) * (self.beat_dur / 2) * 0.9
            start = bar * self.bar_dur + pos * (self.beat_dur / 2)
            on_beat = pos % 2 == 0

            if on_beat and self.rng.random() < 0.7:
                pitch = min(chord_pitches, key=lambda p: abs(p - current_pitch))
                if self.rng.random() < 0.15:
                    pitch += 12 * self.rng.choice([-1, 1])
            else:
                step = self.rng.choice([-2, -1, -1, 0, 1, 1, 2])
                pitch = snap_to_scale(
                    current_pitch + step * 2, self.score.key_root, self.scale
                )

            while pitch < 60:
                pitch += 12
            while pitch > 84:
                pitch -= 12

            current_pitch = pitch
            self.score.add_note(
                pitch=pitch,
                start=start,
                duration=dur,
                velocity=self.rng.randint(70, 100),
                instrument_id=inst_id,
            )

    def _gen_pluck(self, bar: int, chord_degree: int):
        inst_id = self._inst_id("pluck")
        if inst_id is None:
            return
        triad = triad_pitches(self.score.key_root, self.scale, chord_degree, octave=4)
        patterns = [[0, 1, 2, 1], [0, 2, 1, 2], [0, 1, 2, 0], [2, 1, 0, 1]]
        pattern = self.rng.choice(patterns)
        slot_dur = self.beat_dur / 2
        n_slots = self.beats_per_bar * 2
        for i in range(n_slots):
            if self.rng.random() < 0.15:
                continue
            pitch = triad[pattern[i % len(pattern)]]
            start = bar * self.bar_dur + i * slot_dur
            self.score.add_note(
                pitch=pitch,
                start=start,
                duration=slot_dur * 0.9,
                velocity=self.rng.randint(50, 70),
                instrument_id=inst_id,
            )

    def _gen_drums(self, bar: int):
        noise_id = self._inst_id("noise")
        if noise_id is None:
            return
        slot_dur = self.beat_dur / 2
        n_slots = self.beats_per_bar * 2
        for i in range(n_slots):
            if i % 2 == 1 and self.rng.random() < 0.7:
                start = bar * self.bar_dur + i * slot_dur
                self.score.add_note(
                    pitch=60,
                    start=start,
                    duration=slot_dur * 0.3,
                    velocity=self.rng.randint(30, 50),
                    instrument_id=noise_id,
                )


def generate_score(
    seed: int,
    style: str = "electronic",
    length_bars: int = 16,
    beats_per_bar: int = 4,
) -> Score:
    return ProceduralGenerator(seed, style, length_bars, beats_per_bar).generate()


# ============================================================================
#  DSP پایه
# ============================================================================


def midi_to_freq(pitch: int) -> float:
    return 440.0 * 2.0 ** ((pitch - 69) / 12.0)


def adsr(n: int, a: float, d: float, s: float, r: float, sr: int) -> np.ndarray:
    a_n = max(1, int(a * sr))
    d_n = max(1, int(d * sr))
    r_n = max(1, int(r * sr))
    if a_n + d_n + r_n > n:
        scale = n / (a_n + d_n + r_n)
        a_n = max(1, int(a_n * scale))
        d_n = max(1, int(d_n * scale))
        r_n = max(1, int(r_n * scale))
    s_n = max(0, n - a_n - d_n - r_n)
    s_val = float(max(0.0, min(1.0, s)))
    env = np.concatenate(
        [
            np.linspace(0.0, 1.0, a_n, endpoint=False, dtype=np.float32),
            np.linspace(1.0, s_val, d_n, endpoint=False, dtype=np.float32),
            np.full(s_n, s_val, dtype=np.float32),
            np.linspace(s_val, 0.0, r_n, dtype=np.float32),
        ]
    )
    if len(env) < n:
        env = np.pad(env, (0, n - len(env)))
    return env[:n]


def osc_wave(
    name: str,
    freq: float,
    t: np.ndarray,
    sr: int,
    vibrato_hz: float = 0.0,
    vibrato_depth: float = 0.0,
    fm_ratio: float = 2.0,
    fm_index: float = 0.0,
    seed: int = 0,
) -> np.ndarray:
    two_pi = 2.0 * np.pi

    if vibrato_hz > 0.0 and vibrato_depth > 0.0:
        cents = vibrato_depth * np.sin(two_pi * vibrato_hz * t)
        freq_factor = 2.0 ** (cents / 1200.0)
        inst_freq = freq * freq_factor
        phase = two_pi * np.cumsum(inst_freq) / sr
    else:
        phase = two_pi * freq * t

    if name == "sine":
        return np.sin(phase).astype(np.float32)
    if name == "saw":
        return (2.0 * ((freq * t) % 1.0) - 1.0).astype(np.float32)
    if name == "square":
        return np.sign(np.sin(phase)).astype(np.float32)
    if name == "triangle":
        return (2.0 * np.abs(2.0 * ((freq * t) % 1.0) - 1.0) - 1.0).astype(np.float32)
    if name == "fm":
        mod = fm_index * np.sin(two_pi * freq * fm_ratio * t)
        return np.sin(phase + mod).astype(np.float32)
    if name == "noise":
        rng = np.random.default_rng(seed)
        return rng.uniform(-1.0, 1.0, len(t)).astype(np.float32)
    return np.sin(phase).astype(np.float32)


def lowpass_biquad(
    x: np.ndarray, cutoff_hz: float, sr: int, q: float = 0.7
) -> np.ndarray:
    if not _HAS_SCIPY:
        return x
    if cutoff_hz <= 0:
        return x
    nyq = sr / 2.0
    if cutoff_hz >= nyq:
        cutoff_hz = nyq * 0.99
    w0 = 2.0 * np.pi * cutoff_hz / sr
    alpha = np.sin(w0) / (2.0 * max(0.1, q))
    b0 = (1.0 - np.cos(w0)) / 2.0
    b1 = 1.0 - np.cos(w0)
    b2 = b0
    a0 = 1.0 + alpha
    a1 = -2.0 * np.cos(w0)
    a2 = 1.0 - alpha
    b = np.array([b0, b1, b2]) / a0
    a = np.array([a0, a1, a2]) / a0
    return _sp_signal.lfilter(b, a, x).astype(np.float32)


def simple_reverb(audio: np.ndarray, sr: int, wet: float = 0.15) -> np.ndarray:
    if wet <= 0.0 or not _HAS_SCIPY:
        return audio
    ir_len = int(sr * 1.2)
    t_ir = np.arange(ir_len) / sr
    decay = np.exp(-3.0 * t_ir / 0.8).astype(np.float32)
    rng = np.random.default_rng(0xC0FFEE)
    ir_l = rng.standard_normal(ir_len).astype(np.float32) * decay
    ir_r = rng.standard_normal(ir_len).astype(np.float32) * decay
    ir_l /= np.sqrt(np.sum(ir_l**2) + 1e-9)
    ir_r /= np.sqrt(np.sum(ir_r**2) + 1e-9)
    wet_l = _sp_signal.fftconvolve(audio[:, 0], ir_l)[: len(audio)]
    wet_r = _sp_signal.fftconvolve(audio[:, 1], ir_r)[: len(audio)]
    wet_sig = np.stack([wet_l, wet_r], axis=1).astype(np.float32)
    return ((1.0 - wet) * audio + wet * wet_sig).astype(np.float32)


def soft_clip(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    return np.tanh(drive * x).astype(np.float32)


# ============================================================================
#  سنتز
# ============================================================================


def _render_note(note: Note, inst: Instrument, sr: int) -> np.ndarray | None:
    timbre = inst.timbre
    n = int(note.duration * sr)
    if n <= 0:
        return None
    t = np.arange(n, dtype=np.float32) / sr
    freq = midi_to_freq(note.pitch)
    seed = int(note.start * 1000) % (2**32)

    if timbre.detune_cents > 0.0:
        factor = 2.0 ** (timbre.detune_cents / 1200.0)
        v_down = osc_wave(
            timbre.name,
            freq / factor,
            t,
            sr,
            timbre.vibrato_hz,
            timbre.vibrato_depth,
            timbre.fm_ratio,
            timbre.fm_index,
            seed,
        )
        v_mid = osc_wave(
            timbre.name,
            freq,
            t,
            sr,
            timbre.vibrato_hz,
            timbre.vibrato_depth,
            timbre.fm_ratio,
            timbre.fm_index,
            seed + 1,
        )
        v_up = osc_wave(
            timbre.name,
            freq * factor,
            t,
            sr,
            timbre.vibrato_hz,
            timbre.vibrato_depth,
            timbre.fm_ratio,
            timbre.fm_index,
            seed + 2,
        )
        wave = (v_down + v_mid + v_up) / 3.0
    else:
        wave = osc_wave(
            timbre.name,
            freq,
            t,
            sr,
            timbre.vibrato_hz,
            timbre.vibrato_depth,
            timbre.fm_ratio,
            timbre.fm_index,
            seed,
        )

    env = adsr(n, timbre.attack, timbre.decay, timbre.sustain, timbre.release, sr)
    wave = wave * env

    if timbre.filter_cutoff_hz is not None:
        wave = lowpass_biquad(wave, timbre.filter_cutoff_hz, sr, timbre.filter_q)

    wave = wave * (note.velocity / 127.0) * timbre.volume
    return wave.astype(np.float32)


def render_score(score: Score, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Score را به آرایهٔ استریو float32 در بازهٔ [-1, 1] رندر می‌کند."""
    duration = float(score.duration) + 1.0
    total = int(duration * sr)
    mix = np.zeros((total, 2), dtype=np.float32)

    for note in score.notes:
        if note.instrument_id >= len(score.instruments):
            continue
        inst = score.instruments[note.instrument_id]
        wave = _render_note(note, inst, sr)
        if wave is None:
            continue

        start_idx = int(note.start * sr)
        end_idx = min(start_idx + len(wave), total)
        if end_idx <= start_idx:
            continue
        seg = wave[: end_idx - start_idx]

        pan = float(inst.pan)
        left_gain = float(np.cos((pan + 1.0) * np.pi / 4.0))
        right_gain = float(np.sin((pan + 1.0) * np.pi / 4.0))

        mix[start_idx:end_idx, 0] += seg * left_gain
        mix[start_idx:end_idx, 1] += seg * right_gain

    if score.reverb_mix > 0.0:
        mix = simple_reverb(mix, sr, wet=float(score.reverb_mix))
    mix *= float(score.master_volume)
    mix = soft_clip(mix)
    return mix


def render_score_loopable(score: Score, sr: int = SAMPLE_RATE) -> np.ndarray:
    """نسخهٔ قابل لوپ: دنبالهٔ رورب پایان به ابتدای لوپ بعدی می‌ریزد."""
    audio = render_score(score, sr)
    musical_len = int(score.duration * sr)
    if musical_len >= len(audio) or musical_len <= 0:
        return audio
    loop = audio[:musical_len].copy()
    tail = audio[musical_len:]
    mix_len = min(len(tail), len(loop))
    if mix_len > 0:
        loop[:mix_len] = np.tanh(loop[:mix_len] + tail[:mix_len]).astype(np.float32)
    return loop


def render_to_array(
    seed: int,
    style: str = "electronic",
    length_bars: int = 16,
    loop: bool = True,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """راحت‌ترین راه برای بازی‌ها: seed/style را بگیر و آرایهٔ آماده بده."""
    score = generate_score(seed, style, length_bars)
    if loop:
        return render_score_loopable(score, sr)
    return render_score(score, sr)


def render_as_int16(
    seed: int,
    style: str = "electronic",
    length_bars: int = 16,
    loop: bool = True,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """برای pygame.sndarray.make_sound یا soundfile.write."""
    audio = render_to_array(seed, style, length_bars, loop, sr)
    return (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16)


def save_wav(audio: np.ndarray, path: str, sr: int = SAMPLE_RATE) -> None:
    if not _HAS_SF:
        raise RuntimeError("soundfile لازم است. pip install soundfile")
    sf.write(path, audio, sr, subtype="PCM_16")


def play_audio(audio: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    if not _HAS_SD:
        raise RuntimeError("sounddevice لازم است. pip install sounddevice")
    sd.play(audio, samplerate=sr)
    sd.wait()


# ============================================================================
#  فرمت MZEXO
# ============================================================================


@dataclass
class MZEXOFile:
    """فرمت فشردهٔ .mzexo — فقط «دستور پخت» را ذخیره می‌کند."""

    version: int = MZEXO_VERSION
    seed: int = 0
    style: str = "electronic"
    length_bars: int = 16
    beats_per_bar: int = 4
    title: str = ""
    master_volume: float | None = None
    reverb_mix: float | None = None
    embedded_score_json: str | None = None

    def to_bytes(self) -> bytes:
        data = asdict(self)
        raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
        return MZEXO_MAGIC + gzip.compress(raw, compresslevel=9)

    @classmethod
    def from_bytes(cls, blob: bytes) -> "MZEXOFile":
        if blob.startswith(MZEXO_MAGIC):
            magic_len = len(MZEXO_MAGIC)
        elif blob.startswith(_LEGACY_MAGIC):
            magic_len = len(_LEGACY_MAGIC)
        else:
            raise ValueError(
                "Not a valid .mzexo file (bad magic). "
                f"Expected {MZEXO_MAGIC!r} or legacy {_LEGACY_MAGIC!r}."
            )
        raw = gzip.decompress(blob[magic_len:])
        data = json.loads(raw.decode("utf-8"))
        known = {f for f in cls.__dataclass_fields__}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)

    def save(self, path: str) -> int:
        blob = self.to_bytes()
        with open(path, "wb") as f:
            f.write(blob)
        return len(blob)

    @classmethod
    def load(cls, path: str) -> "MZEXOFile":
        with open(path, "rb") as f:
            return cls.from_bytes(f.read())

    def build_score(self) -> Score:
        if self.embedded_score_json:
            score = Score.from_json(self.embedded_score_json)
        else:
            score = generate_score(
                seed=self.seed,
                style=self.style,
                length_bars=self.length_bars,
                beats_per_bar=self.beats_per_bar,
            )
        if self.title:
            score.title = self.title
        if self.master_volume is not None:
            score.master_volume = float(self.master_volume)
        if self.reverb_mix is not None:
            score.reverb_mix = float(self.reverb_mix)
        return score


def from_score(
    score: Score, style: str = "electronic", length_bars: int = 16
) -> MZEXOFile:
    return MZEXOFile(
        seed=score.seed,
        style=style,
        length_bars=length_bars,
        title=score.title,
        master_volume=score.master_volume,
        reverb_mix=score.reverb_mix,
    )


def from_score_embedded(score: Score) -> MZEXOFile:
    return MZEXOFile(title=score.title, embedded_score_json=score.to_json())


# ============================================================================
#  MIDI export (اختیاری)
# ============================================================================

_GM_PROGRAM = {
    "bass": 33,
    "pad": 89,
    "lead": 80,
    "pluck": 24,
    "noise": 0,
}


def score_to_midi(score: Score, path: str) -> str:
    if not _HAS_PM:
        raise RuntimeError("pretty_midi لازم است. pip install pretty_midi")
    pm = pretty_midi.PrettyMIDI(initial_tempo=float(score.tempo_bpm))
    inst_map: dict[int, pretty_midi.Instrument] = {}
    for idx, inst in enumerate(score.instruments):
        is_drum = inst.name == "noise"
        program = 0 if is_drum else _GM_PROGRAM.get(inst.name, 0)
        pm_inst = pretty_midi.Instrument(
            program=program, is_drum=is_drum, name=inst.name
        )
        pm.instruments.append(pm_inst)
        inst_map[idx] = pm_inst

    for note in score.notes:
        pm_inst = inst_map.get(note.instrument_id)
        if pm_inst is None:
            continue
        pm_inst.notes.append(
            pretty_midi.Note(
                velocity=int(max(1, min(127, note.velocity))),
                pitch=int(note.pitch),
                start=float(note.start),
                end=float(note.start + note.duration),
            )
        )
    pm.write(path)
    return path


# ============================================================================
#  Game API
# ============================================================================


class MusicTrack:
    """یک ترک رندرشده با کنترل پخش/لوپ/ولوم/pause.

    از sounddevice برای پخش استفاده می‌کند. اگر sounddevice نصب نباشد،
    فقط می‌توانید از .audio برای موتور صوتی خودتان استفاده کنید.
    """

    def __init__(self, audio: np.ndarray, sr: int = SAMPLE_RATE, loop: bool = True):
        self.audio = audio.astype(np.float32, copy=False)
        self.sr = sr
        self.loop = loop
        self._stream = None
        self._volume = 1.0
        self._playing = False
        self._paused = False
        self._pos = 0
        self._fade_in_frames = 0
        self._fade_pos = 0

    def play(self, volume: float = 1.0, fade_in: float = 0.0) -> None:
        if not _HAS_SD:
            raise RuntimeError(
                "sounddevice برای پخش لازم است. "
                "یا از .audio برای موتور خودتان استفاده کنید."
            )
        if self._stream is not None:
            self.stop()
        self._volume = max(0.0, min(1.0, float(volume)))
        self._playing = True
        self._paused = False
        self._pos = 0
        self._fade_in_frames = max(0, int(fade_in * self.sr))
        self._fade_pos = 0
        self._stream = sd.OutputStream(
            samplerate=self.sr,
            channels=self.audio.shape[1],
            dtype="float32",
            callback=self._callback,
        )
        self._stream.start()

    def _callback(self, outdata, frames, time_info, status):
        if not self._playing or self._paused:
            outdata[:] = 0
            return

        # اعمال fade-in
        if self._fade_pos < self._fade_in_frames:
            fade_remaining = self._fade_in_frames - self._fade_pos
            fade_n = min(frames, fade_remaining)
            self._fade_gain = self._fade_pos / max(1, self._fade_in_frames)
        else:
            fade_n = 0
            self._fade_gain = 1.0

        if not self.loop:
            remaining = len(self.audio) - self._pos
            if remaining <= 0:
                outdata[:] = 0
                self._playing = False
                raise sd.CallbackStop
            n = min(frames, remaining)
            outdata[:n] = self.audio[self._pos : self._pos + n] * self._volume
            outdata[n:] = 0
            if fade_n > 0:
                ramp = np.linspace(self._fade_gain, 1.0, fade_n, dtype=np.float32)[
                    :, None
                ]
                outdata[:fade_n] *= ramp
                self._fade_pos = self._fade_in_frames
            self._pos += n
            if self._pos >= len(self.audio):
                self._playing = False
                raise sd.CallbackStop
        else:
            filled = 0
            while filled < frames:
                avail = len(self.audio) - self._pos
                n = min(avail, frames - filled)
                outdata[filled : filled + n] = (
                    self.audio[self._pos : self._pos + n] * self._volume
                )
                self._pos += n
                filled += n
                if self._pos >= len(self.audio):
                    self._pos = 0
            if fade_n > 0:
                ramp = np.linspace(self._fade_gain, 1.0, fade_n, dtype=np.float32)[
                    :, None
                ]
                outdata[:fade_n] *= ramp
                self._fade_pos = self._fade_in_frames

    def stop(self) -> None:
        self._playing = False
        self._paused = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def set_volume(self, v: float) -> None:
        self._volume = max(0.0, min(1.0, float(v)))

    @property
    def is_playing(self) -> bool:
        return self._playing and not self._paused

    @property
    def is_paused(self) -> bool:
        return self._paused

    def __del__(self):
        try:
            self.stop()
        except Exception:
            pass


class GameMusic:
    """مدیر موسیقی بازی — preload، play، pause، volume.

    استفاده:

        music = GameMusic()
        music.preload("menu",   seed=1, style="ambient",    length_bars=8)
        music.preload("battle", seed=2, style="electronic", length_bars=16)

        music.play("menu", volume=0.6)
        music.play("battle", volume=0.8, fade_in=0.3)
        music.pause()
        music.resume()
        music.set_volume(0.5)
        music.stop()
    """

    def __init__(self, sr: int = SAMPLE_RATE):
        self.sr = sr
        self.tracks: dict[str, MusicTrack] = {}
        self.current: str | None = None

    def preload(
        self,
        name: str,
        seed: int,
        style: str = "electronic",
        length_bars: int = 16,
        loop: bool = True,
    ) -> float:
        """رندر و کش کردن یک ترک. ثانیهٔ صوتی تولیدشده را برمی‌گرداند.

        این تابع بلاک‌کننده است؛ در صفحهٔ بارگذاری صدا بزنید.
        """
        audio = render_to_array(seed, style, length_bars, loop, self.sr)
        self.tracks[name] = MusicTrack(audio, self.sr, loop=loop)
        return len(audio) / self.sr

    def preload_all(self, configs: list[dict]) -> dict[str, float]:
        """چند ترک را یک‌جا preload کن.

        configs = [{"name": "menu", "seed": 1, "style": "ambient", ...}, ...]
        """
        result = {}
        for cfg in configs:
            cfg = dict(cfg)
            name = cfg.pop("name")
            dur = self.preload(name, **cfg)
            result[name] = dur
        return result

    def play(self, name: str, volume: float = 0.7, fade_in: float = 0.0) -> None:
        if name not in self.tracks:
            raise KeyError(
                f"Track '{name}' not preloaded. Available: {list(self.tracks)}"
            )
        if self.current and self.current != name:
            self.tracks[self.current].stop()
        self.tracks[name].play(volume=volume, fade_in=fade_in)
        self.current = name

    def stop(self) -> None:
        if self.current:
            self.tracks[self.current].stop()
            self.current = None

    def pause(self) -> None:
        if self.current:
            self.tracks[self.current].pause()

    def resume(self) -> None:
        if self.current:
            self.tracks[self.current].resume()

    def set_volume(self, v: float) -> None:
        if self.current:
            self.tracks[self.current].set_volume(v)

    def list_tracks(self) -> list[str]:
        return list(self.tracks.keys())

    def is_playing(self, name: str | None = None) -> bool:
        key = name if name is not None else self.current
        if key is None or key not in self.tracks:
            return False
        return self.tracks[key].is_playing

    def __del__(self):
        try:
            self.stop()
        except Exception:
            pass


# ============================================================================
#  CLI
# ============================================================================


def _cli_create(args):
    if args.style not in STYLES:
        print(
            f"Unknown style '{args.style}'. Choose from: {list(STYLES)}",
            file=sys.stderr,
        )
        sys.exit(2)

    output = args.output
    if not os.path.splitext(output)[1]:
        output += ".mzexo"

    if args.from_score:
        with open(args.from_score, encoding="utf-8") as f:
            score = Score.from_json(f.read())
        mz = from_score_embedded(score)
    else:
        score = generate_score(seed=args.seed, style=args.style, length_bars=args.bars)
        mz = from_score(score, style=args.style, length_bars=args.bars)

    size = mz.save(output)
    print(f"✅ Saved: {output}")
    print(f"   size: {size} bytes")
    print(f"   seed={mz.seed} style={mz.style} bars={mz.length_bars}")


def _cli_play(args):
    mz_size = os.path.getsize(args.file)
    mz = MZEXOFile.load(args.file)
    score = mz.build_score()

    t0 = time.time()
    audio = render_score(score, SAMPLE_RATE)
    render_s = time.time() - t0

    if args.wav:
        os.makedirs(os.path.dirname(args.wav) or ".", exist_ok=True)
        save_wav(audio, args.wav, SAMPLE_RATE)
    if args.midi:
        os.makedirs(os.path.dirname(args.midi) or ".", exist_ok=True)
        score_to_midi(score, args.midi)

    wav_size = int(audio.shape[0] * audio.shape[1] * 2)
    print(f"▶ {args.file}")
    print(f"   .mzexo:     {mz_size:,} bytes")
    print(
        f"   WAV:        {wav_size:,} bytes  "
        f"(ratio: {wav_size / max(1, mz_size):,.0f}x)"
    )
    print(f"   duration:   {audio.shape[0] / SAMPLE_RATE:.2f} s")
    print(f"   render:     {render_s:.2f} s")
    print(
        f"   peak/rms:   {float(abs(audio).max()):.3f} / "
        f"{float((audio**2).mean() ** 0.5):.3f}"
    )

    if not args.no_play:
        try:
            play_audio(audio, SAMPLE_RATE)
            print("✅ Done")
        except Exception as e:
            print(f"Playback failed: {e}")
            if args.wav:
                print(f"→ فایل WAV را دستی باز کنید: {args.wav}")


def _cli_render(args):
    mz = MZEXOFile.load(args.file)
    score = mz.build_score()
    audio = render_score(score, SAMPLE_RATE)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    save_wav(audio, args.output, SAMPLE_RATE)
    wav_size = int(audio.shape[0] * audio.shape[1] * 2)
    print(f"✅ Rendered: {args.output}  ({wav_size:,} bytes)")


def _cli_info(args):
    mz = MZEXOFile.load(args.file)
    print(f"File:          {args.file}")
    print(f"  size:        {os.path.getsize(args.file):,} bytes")
    print(f"  version:     {mz.version}")
    print(f"  seed:        {mz.seed}")
    print(f"  style:       {mz.style}")
    print(f"  length_bars: {mz.length_bars}")
    print(f"  beats/bar:   {mz.beats_per_bar}")
    print(f"  title:       {mz.title or '(auto)'}")
    if mz.master_volume is not None:
        print(f"  master_vol:  {mz.master_volume}")
    if mz.reverb_mix is not None:
        print(f"  reverb_mix:  {mz.reverb_mix}")
    if mz.embedded_score_json:
        print(f"  embedded:    yes ({len(mz.embedded_score_json):,} chars)")


def _cli_list_styles(args):
    print("Available styles:")
    for name, cfg in STYLES.items():
        print(f"  - {name}")
        print(f"      tempo:       {cfg['tempo_range']} BPM")
        print(f"      scales:      {', '.join(cfg['scales'])}")
        print(f"      instruments: {[i[0] for i in cfg['instruments']]}")
        print(f"      structure:   {cfg['structure']}")


def _cli():
    p = argparse.ArgumentParser(
        prog="pmusic",
        description=(
            "Procedural Music — generate, play, and render music "
            "from a seed. Files are .mzexo (a few hundred bytes)."
        ),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create", help="ساخت فایل .mzexo از seed/style/bars")
    c.add_argument("--seed", type=int, default=42)
    c.add_argument("--style", default="electronic", choices=list(STYLES))
    c.add_argument("--bars", type=int, default=16)
    c.add_argument("--from-score", default=None)
    c.add_argument(
        "-o",
        "--output",
        required=True,
        help="مسیر خروجی .mzexo (پسوند به‌طور خودکار اضافه می‌شود اگر ندهید)",
    )
    c.set_defaults(func=_cli_create)

    pl = sub.add_parser("play", help="پخش یک .mzexo")
    pl.add_argument("file")
    pl.add_argument("--wav", default=None, help="ذخیره WAV در این مسیر")
    pl.add_argument("--midi", default=None, help="ذخیره MIDI در این مسیر")
    pl.add_argument("--no-play", action="store_true", help="فقط رندر کن")
    pl.set_defaults(func=_cli_play)

    r = sub.add_parser("render", help="رندر .mzexo به WAV")
    r.add_argument("file")
    r.add_argument("-o", "--output", required=True)
    r.set_defaults(func=_cli_render)

    i = sub.add_parser("info", help="اطلاعات .mzexo")
    i.add_argument("file")
    i.set_defaults(func=_cli_info)

    ls = sub.add_parser("list-styles", help="نمایش استایل‌های موجود")
    ls.set_defaults(func=_cli_list_styles)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    _cli()
