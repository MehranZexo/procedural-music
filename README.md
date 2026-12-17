# 🎵 pmusic — موسیقی پروسیجرال با الهام از kkrieger

> یک فایل ۱۵۰ بایتی که یک آهنگ کامل ۳۰ ثانیه‌ای می‌سازد.
> بدون هیچ سمپل، بدون هیچ WAV، فقط **دستور پخت**.

---

## 📑 فهرست

1. [این چیست؟](#-این-چیست)
2. [چرا خاص است؟](#-چرا-خاص-است)
3. [پیش‌نیازها و نصب](#-پیش‌نیازها-و-نصب)
4. [شروع سریع (CLI)](#-شروع-سریع-cli)
5. [استفاده در بازی (GameMusic)](#-استفاده-در-بازی-gamemusic)
6. [چطور آهنگ بسازیم؟](#-چطور-آهنگ-بسازیم)
7. [چطور آهنگ را بخش‌بندی کنیم؟](#-چطور-آهنگ-را-بخش‌بندی-کنیم)
8. [چطور کار می‌کند؟ (عمق فنی)](#-چطور-کار-میکند-عمق-فنی)
9. [فرمت `.mzexo`](#-فرمت-mzexo)
10. [مرجع کامل API](#-مرجع-کامل-api)
11. [مثال‌های کامل](#-مثالهای-کامل)
12. [رفع اشکال](#-رفع-اشکال)
13. [سوالات پرتکرار](#-سوالات-پرتکرار)

---

## 🎯 این چیست؟

`pmusic` یک **کتابخانهٔ تک‌فایلی پایتون** است که موسیقی را **به‌صورت پروسیجرال** تولید می‌کند. یعنی:

- ❌ به‌جای ذخیره کردن یک فایل MP3/WAV بزرگ...
- ✅ فقط یک **`seed`** (یک عدد) و **`style`** (یک رشته) را ذخیره می‌کنیم.
- 🎼 و موسیقی کامل را **در لحظه** از روی آن‌ها می‌سازیم.

این دقیقاً همان فلسفهٔ بازی افسانه‌ای **kkrieger** است (یک بازی کامل در ۹۶ کیلوبایت)، اما این بار در **موسیقی**.

### 📊 مقایسهٔ حجم

| قطعه | حجم | توضیح |
|---|---|---|
| **فایل `.mzexo`** | **~150 بایت** | فقط «دستور پخت» |
| Score JSON | ~30 کیلوبایت | نت‌ها به‌صورت متنی |
| فایل MIDI | ~2 کیلوبایت | فقط نت‌ها |
| **WAV خروجی** | **~5.4 مگابایت** | موج خام ۳۰ ثانیه‌ای |
| **نسبت فشرده‌سازی** | **~36,000x** | 😱 |

با یک آهنگ ۴ دقیقه‌ای، این نسبت به **~۱۰۰,۰۰۰ برابر** می‌رسد!

---

## ✨ چرا خاص است؟

### ۱. حجم فوق‌العاده کم
یک آهنگ کامل در **۱۵۰ بایت**. یعنی می‌توانید **۱۰۰۰ آهنگ** را در **۱۵۰ کیلوبایت** ذخیره کنید!

### ۲. کاملاً قطعی (Deterministic)
همان `seed` همیشه همان موسیقی را می‌دهد. قابل تکرار در هر سیستم و هر زمان.

### ۳. بدون نیاز به فایل صوتی
هیچ سمپل، هیچ کتابخانهٔ صوتی، هیچ WAV. همه‌چیز از **ریاضیات محض** ساخته می‌شود.

### ۴. قابل ویرایش
می‌توانید نت‌ها را دستی تغییر دهید (حالت `embedded`).

### ۵. یک فایل برای همه‌چیز
`pmusic.py` هم کتابخانه است، هم CLI. کپی → استفاده.

---

## 🛠 پیش‌نیازها و نصب

### پیش‌نیازها

- **Python 3.10+**
- کتابخانه‌های زیر (نصب با pip):

```
numpy>=2.1
scipy>=1.14
sounddevice>=0.5      # اختیاری: برای پخش در لحظه
soundfile>=0.12       # اختیاری: برای ذخیره WAV
pretty_midi>=0.2.10   # اختیاری: برای خروجی MIDI
```

### نصب

```powershell
# ۱) ساخت محیط مجازی (توصیه می‌شود)
python -m venv venv
venv\Scripts\activate          # ویندوز
# source venv/bin/activate     # لینوکس/مک

# ۲) نصب کتابخانه‌ها
pip install numpy scipy sounddevice soundfile pretty_midi
```

### فایل‌های پروژه

```
procedural-music/
├── pmusic.py          ← تنها فایل لازم برای استفاده
├── assets/            ← فایل‌های .mzexo و WAV خروجی
└── README.md          ← همین فایل
```

> 💡 **برای استفاده در هر پروژهٔ دیگر، فقط `pmusic.py` را کپی کنید.** تمام.

---

## 🚀 شروع سریع (CLI)

### ۱) دیدن استایل‌های موجود

```powershell
python pmusic.py list-styles
```

خروجی:
```
Available styles:
  - electronic
      tempo:       (110, 140) BPM
      scales:      minor, dorian
      instruments: ['bass', 'pad', 'lead', 'pluck']
      structure:   ['intro', 'A', 'B', 'A']
  - ambient
      tempo:       (70, 95) BPM
      scales:      major, dorian, pentatonic_major
      instruments: ['bass', 'pad', 'lead', 'pluck']
      structure:   ['intro', 'A', 'B', 'A', 'outro']
  - chiptune
      tempo:       (130, 180) BPM
      scales:      major, minor
      instruments: ['bass', 'lead', 'pluck', 'noise']
      structure:   ['A', 'B', 'A']
```

### ۲) ساخت یک فایل `.mzexo`

```powershell
python pmusic.py create --seed 42 --style electronic --bars 16 -o assets/song.mzexo
```

خروجی:
```
✅ Saved: assets/song.mzexo
   size: 148 bytes
   seed=42 style=electronic bars=16
```

### ۳) دیدن اطلاعات

```powershell
python pmusic.py info assets/song.mzexo
```

### ۴) پخش و ذخیره

```powershell
python pmusic.py play assets/song.mzexo --wav assets/song.wav --midi assets/song.mid
```

خروجی:
```
▶ assets/song.mzexo
   .mzexo:     148 bytes
   WAV:        5,415,848 bytes  (ratio: 36,594x)
   duration:   30.70 s
   render:     0.39 s
   peak/rms:   0.591 / 0.101
✅ Done
```

### ۵) رندر بدون پخش

```powershell
python pmusic.py render assets/song.mzexo -o assets/song.wav
```

---

## 🎮 استفاده در بازی (GameMusic)

### مثال حداقلی

```python
from pmusic import GameMusic

music = GameMusic()

# در صفحهٔ بارگذاری:
music.preload("menu", seed=1, style="ambient", length_bars=8)
music.preload("battle", seed=2, style="electronic", length_bars=16)
music.preload("gameover", seed=3, style="ambient", length_bars=4)

# در بازی:
music.play("menu", volume=0.6, fade_in=0.5)

# وقتی بازیکن وارد بازی شد:
music.play("battle", volume=0.8, fade_in=0.3)

# کنترل‌ها:
music.pause()  # مکث
music.resume()  # ادامه
music.set_volume(0.5)  # تغییر ولوم
music.stop()  # قطع کامل
```

### پیش‌بارگذاری دسته‌ای

```python
music = GameMusic()
music.preload_all(
    [
        {"name": "menu", "seed": 1, "style": "ambient", "length_bars": 8},
        {"name": "battle", "seed": 2, "style": "electronic", "length_bars": 16},
        {"name": "victory", "seed": 3, "style": "chiptune", "length_bars": 8},
        {"name": "gameover", "seed": 4, "style": "ambient", "length_bars": 4},
    ]
)
```

### استفاده با Pygame

اگر از Pygame استفاده می‌کنید، `pmusic` مستقیماً با آن کار می‌کند:

```python
import pygame
from pmusic import render_as_int16, SAMPLE_RATE

pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2)

# ساخت صدای قابل لوپ
pcm16 = render_as_int16(seed=42, style="electronic", length_bars=16, loop=True)
sound = pygame.sndarray.make_sound(pcm16)
sound.play(loops=-1)  # لوپ بی‌نهایت
```

### استفاده در هر موتور دیگری

`pmusic` آرایه‌های NumPy خالص برمی‌گرداند. کافی است آن‌ها را به موتور خودتان بدهید:

```python
from pmusic import render_to_array, SAMPLE_RATE

# آرایهٔ float32 استریو در بازهٔ [-1, 1]، شکل (n_samples, 2)
audio = render_to_array(seed=42, style="electronic", length_bars=16, loop=True)

# → Godot: AudioStreamGenerator
# → Unity: AudioClip.Create + SetData
# → Web: AudioBuffer
# → هر موتور دیگری: مستقیماً استفاده کنید
```

---

## 🎼 چطور آهنگ بسازیم؟

سه راه برای ساختن آهنگ دارید:

### راه ۱: از روی seed (ساده‌ترین)

فقط یک عدد بدهید و موسیقی بگیرید:

```python
from pmusic import generate_score

# هر seed یک آهنگ متفاوت
score = generate_score(seed=12345, style="electronic", length_bars=16)
```

**seed چطور کار می‌کند؟** هر عدد صحیح (0، 1، 42، 999999...) یک موسیقی منحصربه‌فرد می‌دهد. برای کشف آهنگ‌های مختلف، seed را عوض کنید:

```python
for seed in [1, 2, 3, 42, 100, 999]:
    score = generate_score(seed=seed, style="ambient", length_bars=8)
    print(
        f"seed={seed}: {score.tempo_bpm:.0f} BPM, "
        f"key={score.key_root}, scale={score.key_scale}"
    )
```

### راه ۲: تغییر دستی Score (پیشرفته)

اگر می‌خواهید نت‌ها را دستی تغییر دهید:

```python
from pmusic import generate_score, Score, Note, Instrument, Timbre

# ۱) یک Score پایه بساز
score = generate_score(seed=42, style="electronic", length_bars=8)

# ۲) یک نت جدید اضافه کن (مثلاً یک ضربهٔ قوی)
score.add_note(
    pitch=60,  # C4
    start=0.0,  # از ابتدا
    duration=0.5,  # نیم ثانیه
    velocity=127,  # حداکثر شدت
    instrument_id=0,  # ساز اول (bass)
)

# ۳) یک ساز جدید اضافه کن
new_inst_id = score.add_instrument(
    Instrument(
        name="synth",
        channel=5,
        timbre=Timbre(
            name="saw",
            attack=0.01,
            release=0.2,
            volume=0.8,
            filter_cutoff_hz=1500,
            vibrato_hz=5.0,
            vibrato_depth=10.0,
        ),
        pan=0.3,  # کمی به راست
    )
)

# ۴) نت‌های ساز جدید را اضافه کن
for i, pitch in enumerate([60, 64, 67, 72]):
    score.add_note(
        pitch=pitch,
        start=i * 0.5,
        duration=0.4,
        velocity=100,
        instrument_id=new_inst_id,
    )

score.recompute_duration()

# ۵) ذخیره به‌صورت mzexo (حالت embedded — کل Score داخل فایل)
from pmusic import from_score_embedded

mz = from_score_embedded(score)
mz.save("assets/custom.mzexo")
```

### راه ۳: ساخت استایل سفارشی (حرفه‌ای‌ترین)

می‌توانید یک `style` جدید به `STYLES` اضافه کنید. فایل `pmusic.py` را باز کنید و به دیکشنری `STYLES` این را اضافه کنید:

```python
# در pmusic.py، داخل STYLES:
"lofi": {
    "tempo_range": (70, 85),
    "scales": ["dorian", "minor"],
    "instruments": [
        ("bass", "sine", {
            "attack": 0.02, "release": 0.3, "volume": 0.7,
            "filter_cutoff_hz": 400,
        }),
        ("pad", "triangle", {
            "attack": 0.8, "release": 1.2, "volume": 0.4,
            "detune_cents": 6, "filter_cutoff_hz": 1800,
        }),
        ("lead", "sine", {
            "attack": 0.01, "decay": 0.3, "sustain": 0.2, "release": 0.8,
            "volume": 0.35, "vibrato_hz": 3.5, "vibrato_depth": 25.0,
        }),
        ("pluck", "triangle", {
            "attack": 0.01, "decay": 0.15, "sustain": 0.05, "release": 0.4,
            "volume": 0.3, "filter_cutoff_hz": 2500,
        }),
    ],
    "structure": ["intro", "A", "A", "B", "A", "outro"],
},
```

سپس:

```powershell
python pmusic.py create --seed 7 --style lofi --bars 16 -o assets/lofi.mzexo
```

---

## 🧩 چطور آهنگ را بخش‌بندی کنیم؟

سؤال خوبی است! موسیقی ما **از قبل بخش‌بندی شده** — هر آهنگ از چند **`Section`** تشکیل شده که با نام‌هایی مثل `intro`، `A`، `B`، `outro` مشخص می‌شوند.

### ۱) دیدن بخش‌های یک آهنگ

```python
from pmusic import generate_score

score = generate_score(seed=42, style="electronic", length_bars=16)

for sec in score.sections:
    print(
        f"{sec.name:10s}  start={sec.start:6.2f}s  "
        f"dur={sec.duration:5.2f}s  mood={sec.mood}"
    )
```

خروجی:
```
intro       start=  0.00s  dur= 4.15s  mood=intro
A           start=  4.15s  dur= 4.15s  mood=A
B           start=  8.30s  dur= 4.15s  mood=B
A           start= 12.45s  dur= 4.15s  mood=A
```

### ۲) بخش‌ها چطور تعریف می‌شوند؟

بخش‌بندی از فیلد `structure` در استایل می‌آید. مثلاً برای `electronic`:

```python
"structure": ["intro", "A", "B", "A"]
```

این یعنی ۴ بخش، به ترتیب: intro → A → B → A. `length_bars` بین این‌ها تقسیم می‌شود.

### ۳) بخش‌ها چطور موسیقی را تغییر می‌دهند؟

هر نام بخش یک **پیکربندی متفاوت** به مولد می‌دهد:

| نام بخش | سازها | توضیح |
|---|---|---|
| `intro` | bass + pad + pluck (بدون lead) | شروع آرام |
| `A` | همه + درام | بخش اصلی |
| `B` | همه + درام + ملودی متراکم‌تر (density=0.6) | بخش متنوع |
| `outro` | فقط bass + pad | پایان آرام |

این در تابع `_section_config` در `pmusic.py` تعریف شده:

```python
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
```

### ۴) تغییر ساختار (سفارشی‌سازی)

می‌خواهید ساختار متفاوتی داشته باشید؟ در `STYLES`، `structure` را عوض کنید:

```python
# مثلاً برای electronic:
"structure": ["intro", "A", "B", "A", "B", "outro"]
```

یا برای یک آهنگ کوتاه:

```python
"structure": ["A", "B"]   # فقط ۲ بخش
```

### ۵) برش زدن یک بخش خاص (استخراج یک Section)

اگر فقط می‌خواهید بخش `B` را جدا کنید:

```python
from pmusic import generate_score, render_score, Score

score = generate_score(seed=42, style="electronic", length_bars=16)

# پیدا کردن بخش B
b_section = next(s for s in score.sections if s.name == "B")
start, end = b_section.start, b_section.start + b_section.duration

# ساخت یک Score جدید که فقط نت‌های B را دارد
sub_score = Score(
    title=f"{score.title}-B",
    tempo_bpm=score.tempo_bpm,
    key_root=score.key_root,
    key_scale=score.key_scale,
    instruments=score.instruments,
    master_volume=score.master_volume,
    reverb_mix=score.reverb_mix,
)

for note in score.notes:
    if start <= note.start < end:
        sub_score.notes.append(
            Note(
                pitch=note.pitch,
                start=note.start - start,  # شیفت به ابتدای زمان
                duration=note.duration,
                velocity=note.velocity,
                instrument_id=note.instrument_id,
            )
        )

sub_score.recompute_duration()
audio = render_score(sub_score)
```

### ۶) چرا بخش‌بندی مفید است؟

- **استفاده در بازی**: می‌توانید یک آهنگ را در چند موقعیت پخش کنید (مثلاً `intro` برای منو، `A` برای گیم‌پلی، `B` برای باس‌فایت)
- **تنوع در لوپ**: می‌توانید فقط بخش `A` را لوپ کنید تا یک قطعهٔ کوتاه‌تر و یکنواخت‌تر بسازید
- **کنترل هنری**: می‌دانید در هر لحظه چه اتفاقی می‌افتد

---

## 🔬 چطور کار می‌کند؟ (عمق فنی)

این بخش برای کنجکاوهاست. اگر فقط می‌خواهید استفاده کنید، می‌توانید از این بخش بگذرید.

### معماری کلی

```
   seed + style
       │
       ▼
┌──────────────────────────┐
│  ProceduralGenerator     │  ← ۱. ساخت Score
│  (random.Random(seed))   │
└──────────────┬───────────┘
               │
               ▼
┌──────────────────────────┐
│  Score (نمادین)          │  ← ۲. نت‌ها، سازها، بخش‌ها
└──────────────┬───────────┘
               │
               ▼
┌──────────────────────────┐
│  render_score()          │  ← ۳. سنتز صدا
│  ├─ osc_wave()           │
│  ├─ adsr()               │
│  ├─ lowpass_biquad()     │
│  ├─ simple_reverb()      │
│  └─ soft_clip()          │
└──────────────┬───────────┘
               │
               ▼
       Audio (numpy array)
       (n_samples, 2) float32
```

### مرحله ۱: تولید Score (نمادین)

#### استفاده از RNG قطعی

```python
self.rng = random.Random(seed)
```

`random.Random(seed)` یک **مولد اعداد تصادفی قطعی** است. یعنی با همان seed، همیشه همان دنباله اعداد تولید می‌شود. این **پایهٔ determinism** ماست.

#### انتخاب تونالیته و گام

```python
self.score.key_root = self.rng.randint(0, 11)  # 0=C, 1=C#, ...
self.scale_name = self.rng.choice(self.style_cfg["scales"])  # major/minor/...
self.scale = SCALES[self.scale_name]  # [0,2,4,5,7,9,11]
```

#### انتخاب پیشرفت آکورد

```python
progs = PROGRESSIONS.get(self.scale_name)
self.progression = list(self.rng.choice(progs))
# مثلاً [0, 5, 3, 4] = I - vi - IV - V
```

#### تولید نت‌ها برای هر ساز

هر ساز الگوی خودش را دارد:

**باس** (ریتم ساده، اکتاو ۲):
```python
patterns = [[0, 2], [0, 1.5, 2, 3.5], [0, 1, 2, 3], [0, 2.5]]
# 0 و 2 = ضرب اول و سوم
```

**پد** (تریاد طولانی، اکتاو ۳):
```python
triad = triad_pitches(key_root, scale, chord_degree, octave=3)
# کل تریاد به‌طور همزمان نواخته می‌شود
```

**ملودی** (نت‌های تصادفی داخل گام، اکتاو ۴):
```python
# در هر نت:
# - اگر روی ضرب قوی باشیم → نزدیک‌ترین نت آکورد
# - وگرنه → گام تصادفی داخل scale
pitch = snap_to_scale(current_pitch + step * 2, key_root, scale)
```

**پلاک** (آرپژ، اکتاو ۴):
```python
patterns = [[0, 1, 2, 1], [0, 2, 1, 2], [0, 1, 2, 0], [2, 1, 0, 1]]
# 0, 1, 2 = ایندکس نت در تریاد
```

**درام** (نویز روی ضرب‌های ضعیف):
```python
if i % 2 == 1 and rng.random() < 0.7:
    # نویز روی ضرب‌های 2 و 4
```

### مرحله ۲: سنتز صدا

#### اسیلاتور (`osc_wave`)

هر نوع موج با فرمول ریاضی:

| نوع | فرمول | ویژگی |
|---|---|---|
| `sine` | `sin(2πft)` | خالص، بدون هارمونیک |
| `saw` | `2·(ft mod 1) − 1` | همهٔ هارمونیک‌ها، روشن |
| `square` | `sign(sin(2πft))` | فقط هارمونیک‌های فرد |
| `triangle` | `2·|2·(ft mod 1) − 1| − 1` | ملایم‌تر از saw |
| `fm` | `sin(2πft + I·sin(2π·f·ratio·t))` | دیجیتال، شناور |
| `noise` | `rand(-1, 1)` | درام/افکت |

#### ویبراتو

مدولاسیون فرکانس بر حسب **سنت**:

```python
cents = vibrato_depth * sin(2π * vibrato_hz * t)
freq_factor = 2 ** (cents / 1200)   # 1200 cents = 1 octave
inst_freq = freq * freq_factor
phase = 2π * cumsum(inst_freq) / sr  # انتگرال برای فاز
```

> 💡 چرا `cumsum`؟ چون فرکانس لحظه‌ای متغیر است و فاز باید انتگرال آن باشد.

#### پوش ADSR (`adsr`)

```python
a_n = attack * sr  # خطی: 0 → 1
d_n = decay * sr  # خطی: 1 → sustain
s_n = n - a_n - d_n - r_n  # ثابت
r_n = release * sr  # خطی: sustain → 0
```

اگر مجموع > طول نت باشد، **نسبی فشرده** می‌شود.

#### دیتون/کوروس

سه نسخه از موج با انحراف ±cents:

```python
v_down = osc(freq / factor)
v_mid = osc(freq)
v_up = osc(freq * factor)
wave = (v_down + v_mid + v_up) / 3
```

نتیجه: صدای **پهن‌تر و غنی‌تر** (chorus-like).

#### فیلتر پایین‌گذر (`lowpass_biquad`)

فیلتر RBJ biquad ۲-قطبی:

```python
w0 = 2π * cutoff / sr
alpha = sin(w0) / (2 * q)       # q = رزونانس
# ضرایب b0, b1, b2, a0, a1, a2
y = lfilter(b, a, x)            # اعمال فیلتر
```

- `q = 0.7`: بدون رزونانس (ملایم)
- `q = 1.5`: رزونانس کم
- `q = 5.0`: رزونانس شدید (synth-like)

#### رورب (`simple_reverb`)

کانولوشن با یک **پاسخ ضربهٔ مصنوعی**:

```python
# ساخت پاسخ ضربه: نویز با محو نمایی
ir = randn(1.2 * sr) * exp(-3 * t / 0.8)
ir /= sqrt(sum(ir ^ 2))  # نرمال‌سازی انرژی

# کانولوشن
wet = fftconvolve(audio, ir)[: len(audio)]
out = (1 - wet_mix) * audio + wet_mix * wet
```

#### Soft Clip (`soft_clip`)

جلوگیری از اعوجاج دیجیتال:

```python
y = tanh(drive * x)
```

`tanh` به‌جای برش سخت (hard clip) استفاده می‌شود تا صدا **گرم‌تر** باشد.

### مرحله ۳: میکس استریو

هر نت با **equal-power panning** به چپ/راست پخش می‌شود:

```python
left_gain = cos((pan + 1) * π / 4)
right_gain = sin((pan + 1) * π / 4)
```

- `pan = -1`: کاملاً چپ
- `pan = 0`: وسط (gain = 0.707 هر دو طرف)
- `pan = +1`: کاملاً راست

---

## 📦 فرمت `.mzexo`

فایل `.mzexo` یک فایل **باینری فوق‌فشرده** است:

```
┌─────────────┬────────────────────────────┐
│  MZX1       │  gzip(JSON)                │
│  (4 bytes)  │  (متغیر، معمولاً ~150 بایت)│
└─────────────┴────────────────────────────┘
```

### محتوای JSON داخلی

```json
{
  "version": 1,
  "seed": 42,
  "style": "electronic",
  "length_bars": 16,
  "beats_per_bar": 4,
  "title": "",
  "master_volume": null,
  "reverb_mix": null,
  "embedded_score_json": null
}
```

### حالت‌های فایل

**۱) حالت فشرده (پیش‌فرض):** فقط seed + style + length. حجم ~۱۵۰ بایت. Score در لحظه بازسازی می‌شود.

**۲) حالت embedded:** کل Score به‌صورت JSON داخل فایل. حجم ~۲-۵ کیلوبایت (بعد از gzip). برای Score‌های دست‌ساز استفاده می‌شود.

### سازگاری با `.pmz` قدیمی

Magic قدیمی `PMZ1` هنوز پذیرفته می‌شود:

```python
blob = b"PMZ1" + gzip_data  # فایل قدیمی
mz = MZEXOFile.from_bytes(blob)  # کار می‌کند ✅
```

---

## 📚 مرجع کامل API

### توابع تولید

```python
generate_score(seed, style="electronic", length_bars=16, beats_per_bar=4) -> Score
```
Score کامل تولید می‌کند.

### توابع سنتز

```python
render_score(score, sr=44100) -> np.ndarray
```
Score را به آرایهٔ استریو `(n_samples, 2)` float32 رندر می‌کند.

```python
render_score_loopable(score, sr=44100) -> np.ndarray
```
مثل بالا، ولی دنبالهٔ رورب پایان به ابتدای لوپ می‌ریزد (برای لوپ بدون درز).

```python
render_to_array(seed, style="electronic", length_bars=16, loop=True, sr=44100) -> np.ndarray
```
راحت‌ترین راه: seed و style بدهید، آرایهٔ آماده بگیرید.

```python
render_as_int16(seed, style="electronic", length_bars=16, loop=True, sr=44100) -> np.ndarray
```
نسخهٔ int16 (برای `pygame.sndarray.make_sound`).

### توابع ذخیره/پخش

```python
save_wav(audio, path, sr=44100) -> None
```
ذخیره به فایل WAV.

```python
play_audio(audio, sr=44100) -> None
```
پخش در لحظه با `sounddevice`.

### کلاس‌های داده

```python
Score(
    title,
    tempo_bpm,
    key_root,
    key_scale,
    seed,
    duration,
    instruments,
    notes,
    sections,
    master_volume,
    reverb_mix,
)
```

```python
Note(pitch, start, duration, velocity=90, instrument_id=0)
```

```python
Instrument(name, channel, timbre, pan=0.0)
```

```python
Timbre(
    name,
    attack,
    decay,
    sustain,
    release,
    volume,
    detune_cents,
    filter_cutoff_hz,
    vibrato_hz,
    vibrato_depth,
    harmonics,
    fm_ratio,
    fm_index,
    filter_q,
)
```

```python
Section(name, start, duration, mood="")
```

### فرمت `.mzexo`

```python
MZEXOFile(version, seed, style, length_bars, beats_per_bar, title,
          master_volume, reverb_mix, embedded_score_json)

# متدها:
.save(path) -> int         # ذخیره، حجم را برمی‌گرداند
.load(path) -> MZEXOFile   # بارگذاری از فایل
.from_bytes(blob) -> MZEXOFile
.to_bytes() -> bytes
.build_score() -> Score    # بازسازی Score

# توابع کمکی:
from_score(score, style, length_bars) -> MZEXOFile
from_score_embedded(score) -> MZEXOFile
```

### Game API

```python
GameMusic(sr=44100)

# متدها:
.preload(name, seed, style, length_bars, loop) -> float
    # رندر و کش یک ترک. ثانیهٔ صوتی تولیدشده را برمی‌گرداند.

.preload_all(configs) -> dict[str, float]
    # چند ترک را یک‌جا.

.play(name, volume=0.7, fade_in=0.0)
.pause()
.resume()
.stop()
.set_volume(v)
.list_tracks() -> list[str]
.is_playing(name=None) -> bool
```

```python
MusicTrack(audio, sr, loop)

# متدها:
.play(volume=1.0, fade_in=0.0)
.stop()
.pause()
.resume()
.set_volume(v)
.is_playing -> bool
.is_paused -> bool
```

### توابع MIDI

```python
score_to_midi(score, path) -> str
```
Score را به فایل MIDI استاندارد تبدیل می‌کند.

---

## 💡 مثال‌های کامل

### مثال ۱: بازی منو با چند آهنگ

```python
import pygame
from pmusic import GameMusic

pygame.init()

music = GameMusic()
music.preload_all(
    [
        {"name": "menu", "seed": 1, "style": "ambient", "length_bars": 8},
        {"name": "battle", "seed": 2, "style": "electronic", "length_bars": 16},
        {"name": "victory", "seed": 3, "style": "chiptune", "length_bars": 8},
        {"name": "gameover", "seed": 4, "style": "ambient", "length_bars": 4},
    ]
)

# شروع در منو
music.play("menu", volume=0.6, fade_in=1.0)

# ... حلقهٔ بازی ...
# وقتی بازیکن Start زد:
music.play("battle", volume=0.8, fade_in=0.3)

# وقتی بازیکن باخت:
music.play("gameover", volume=0.5, fade_in=0.5)
```

### مثال ۲: کشف آهنگ‌های موردعلاقه

```python
from pmusic import generate_score, render_score, save_wav

# ۲۰ آهنگ مختلف بساز، به دلخواه یکی را ذخیره کن
for seed in range(20):
    score = generate_score(seed=seed, style="ambient", length_bars=4)
    audio = render_score(score)
    save_wav(audio, f"assets/explore_{seed:02d}.wav")
    print(
        f"seed={seed:2d}: {score.tempo_bpm:.0f} BPM, "
        f"scale={score.key_scale}, notes={len(score.notes)}"
    )
```

### مثال ۳: آهنگ با ساختار دلخواه

```python
from pmusic import generate_score, render_score_loopable, save_wav

score = generate_score(seed=42, style="electronic", length_bars=8)

# تغییر دستی بخش‌ها
score.sections[0].mood = "calm"  # intro
score.sections[1].mood = "energetic"  # A

# اضافه کردن یک ساز دستی
from pmusic import Instrument, Timbre

extra_id = score.add_instrument(
    Instrument(
        name="fx",
        channel=7,
        timbre=Timbre(
            name="fm", attack=0.001, release=0.5, fm_ratio=3.0, fm_index=2.0, volume=0.3
        ),
        pan=-0.5,
    )
)

# اضافه کردن یک نت افکت
score.add_note(pitch=84, start=0.0, duration=1.0, velocity=100, instrument_id=extra_id)

score.recompute_duration()
audio = render_score_loopable(score)
save_wav(audio, "assets/custom_fx.wav")
```

### مثال ۴: ترکیب چند آهنگ

```python
from pmusic import generate_score, render_score, save_wav
import numpy as np

# دو آهنگ مختلف بساز
score1 = generate_score(seed=1, style="ambient", length_bars=4)
score2 = generate_score(seed=2, style="chiptune", length_bars=4)

audio1 = render_score(score1)
audio2 = render_score(score2)

# مکسر ساده (overlay با هم)
n = min(len(audio1), len(audio2))
mixed = 0.5 * audio1[:n] + 0.5 * audio2[:n]
save_wav(mixed, "assets/mixed.wav")
```

### مثال ۵: استخراج یک بخش خاص

```python
from pmusic import generate_score, Score, Note, render_score, save_wav

score = generate_score(seed=42, style="electronic", length_bars=16)

# فقط بخش B را بردار
b = next(s for s in score.sections if s.name == "B")
start, end = b.start, b.start + b.duration

sub = Score(
    title=f"{score.title}-B",
    tempo_bpm=score.tempo_bpm,
    key_root=score.key_root,
    key_scale=score.key_scale,
    instruments=score.instruments,
    master_volume=score.master_volume,
    reverb_mix=score.reverb_mix,
)

for note in score.notes:
    if start <= note.start < end:
        sub.notes.append(
            Note(
                pitch=note.pitch,
                start=note.start - start,
                duration=note.duration,
                velocity=note.velocity,
                instrument_id=note.instrument_id,
            )
        )

sub.recompute_duration()
save_wav(render_score(sub), "assets/section_B.wav")
print(f"B section: {sub.duration:.1f}s, {len(sub.notes)} notes")
```

---

## 🔧 رفع اشکال

### خطای `sounddevice` هنگام پخش

```
Playback failed: Error querying device -1
```

**راه‌حل:** دستگاه خروجی صدا را مشخص کنید:

```python
import sounddevice as sd

print(sd.query_devices())  # لیست دستگاه‌ها
sd.default.device = 2  # مثلاً شمارهٔ ۲ را انتخاب کنید
```

یا از `render_score` + `save_wav` استفاده کنید و WAV را دستی باز کنید.

### خطای `ModuleNotFoundError: No module named 'pmusic'`

مطمئن شوید `pmusic.py` در **همان پوشه‌ای** است که اسکریپت‌تان را اجرا می‌کنید. یا:

```python
import sys

sys.path.insert(0, "path/to/pmusic_folder")
import pmusic
```

### رندر خیلی کند است

- `length_bars` را کم کنید (مثلاً 4 یا 8)
- `scipy` را نصب کنید (بدون آن، فیلتر و رورب کار نمی‌کنند)
- در حین رندر، کارهای دیگر را متوقف کنید

### صدای موسیقی خیلی کم یا زیاد است

- `score.master_volume` را تنظیم کنید (پیش‌فرض 0.8)
- `score.reverb_mix` را کم کنید (پیش‌فرض 0.15)
- در `MusicTrack.play(volume=...)` ولوم را تغییر دهید

### فایل `.mzexo` قابل خواندن نیست

```
ValueError: Not a valid .mzexo file (bad magic)
```

فایل یا خراب است یا فرمت متفاوتی دارد. مطمئن شوید با `pmusic.py` ساخته شده. magic باید `b"MZX1"` یا `b"PMZ1"` (قدیمی) باشد.

---

## ❓ سوالات پرتکرار

### س: آیا می‌توانم موسیقی را در فروش تجاری استفاده کنم؟

بله. کد `pmusic` آزاد است و موسیقی تولیدشده توسط آن هم مال شماست. (توجه: کد اصلی از شماست.)

### س: چطور می‌توانم یک سبک جدید (مثلاً jazz) اضافه کنم؟

در `pmusic.py`، دیکشنری `STYLES` را باز کنید و یک ورودی جدید اضافه کنید. ساختار آن را از `electronic` کپی کنید و سازها/گام‌ها/ساختار را عوض کنید.

### س: چطور می‌توانم ویولن یا پیانو واقعی‌تر بسازم؟

`pmusic` از اسیلاتورهای ساده استفاده می‌کند (sine, saw, ...). برای صدای واقعی‌تر:
- از `harmonics` در `Timbre` برای بسط فوریه دستی استفاده کنید
- یا در آینده یک لایهٔ سمپل + SD-Piano اضافه کنید

### س: آیا می‌توانم آهنگ را در Unity/Godot/Web استفاده کنم؟

بله! `render_to_array` آرایهٔ NumPy برمی‌گرداند. کافی است به فرمت موتور خودتان تبدیل کنید:

- **Unity:** `AudioClip.Create` + `SetData` (int16 یا float)
- **Godot:** `AudioStreamGenerator` + `push_frame`
- **Web:** `AudioBuffer` + `copyToChannel`

### س: چرا فایل `.mzexo` من ۱۵۰ بایت نیست؟

اگر از `from_score_embedded` استفاده کرده‌اید، کل Score داخل فایل است → حجم ~۲-۵ کیلوبایت. این طبیعی است. برای حالت فوق‌فشرده از `from_score` استفاده کنید (فقط seed + style).

### س: چطور می‌توانم آهنگ را در پس‌زمینه بازی به‌صورت لوپ پخش کنم؟

```python
music = GameMusic()
music.preload("bg", seed=42, style="ambient", length_bars=8, loop=True)
music.play("bg", volume=0.5)
```

`loop=True` باعث می‌شود `render_score_loopable` استفاده شود (بدون درز).

### س: آیا می‌توانم موسیقی را با تغییر یک نت در لحظه تغییر دهم؟

`pmusic` موسیقی را در **زمان preload** رندر می‌کند، نه به‌صورت زنده. برای تغییر در لحظه، باید ترک جدیدی preload کنید یا از `render_score` روی یک Score تغییر‌یافته استفاده کنید.

---

## 🎓 نتیجه‌گیری

`pmusic` یک **آزمایشگاه فلسفی** است: نشان می‌دهد که موسیقی می‌تواند به **الگوریتم** فروکاسته شود، درست همان‌طور که kkrieger گرافیک را به الگوریتم فروکاست.

- **۱۵۰ بایت** → **۳۰ ثانیه موسیقی** → **۵.۴ مگابایت WAV**
- **نسبت ~۳۶,۰۰۰x**
- **یک فایل، همه‌چیز**

امیدواریم این ابزار برای پروژه‌های بازی‌تان مفید باشد. 🎵🎮

---

**نسخه:** `1.0`
**مجوز:** آزاد (کد خودتان است)
**ساخته‌شده با الهام از:** [kkrieger](https://en.wikipedia.org/wiki/.kkrieger) (2004)