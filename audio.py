import time
import threading

import numpy as np
import sounddevice as sd


SOUND_DEVICE = 8
SAMPLE_RATE = 48000

ALPHA_UP = 0.25
ALPHA_DOWN = 0.05

FLASH_INTERVAL = 0.18
FLASH_BOOST = 0.3

BRIGHTNESS_STEP_DOWN = -6
BRIGHTNESS_STEP_UP = 12


brightness = 0
smoothed_level = 0.0
last_flash = 0.0

running_max = 1.0
avg_bass = 0.0

brightness_lock = threading.Lock()


def audio_callback(indata, frames, time_info, status):
    global brightness, running_max, avg_bass
    global smoothed_level, last_flash

    samples = indata[:, 0].astype(np.float32)

    fft = np.abs(np.fft.rfft(samples))
    freqs = np.fft.rfftfreq(len(samples), 1 / SAMPLE_RATE)

    mask = (freqs >= 30) & (freqs <= 180)
    bass = fft[mask].mean() if np.any(mask) else 0.0

    avg_bass = avg_bass * 0.95 + bass * 0.05
    onset = max(0.0, bass - avg_bass - avg_bass * 0.15)

    level = bass * 0.85 + onset * 0.8

    running_max = max(level, running_max * 0.997)

    level /= max(running_max, 1e-6)
    level = np.clip(level, 0, 1)
    level = level ** 0.5

    now = time.monotonic()

    flash = 0.0
    if onset > 0 and now - last_flash > FLASH_INTERVAL:
        flash = FLASH_BOOST
        last_flash = now

    target_level = np.clip(level + flash, 0, 1)

    if target_level > smoothed_level:
        smoothed_level += ALPHA_UP * (target_level - smoothed_level)
    else:
        smoothed_level += ALPHA_DOWN * (target_level - smoothed_level)

    target_brightness = int(smoothed_level * 255)

    with brightness_lock:
        diff = target_brightness - brightness
        diff = int(np.clip(diff, BRIGHTNESS_STEP_DOWN, BRIGHTNESS_STEP_UP))
        brightness += diff


def get_brightness():
    with brightness_lock:
        return brightness


def start_audio():
    stream = sd.InputStream(
        device=SOUND_DEVICE,
        channels=2,
        samplerate=SAMPLE_RATE,
        callback=audio_callback,
        blocksize=1024,
    )

    stream.start()
    return stream
