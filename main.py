import subprocess
import time
from collections import deque

import numpy as np
import serial
import sounddevice as sd

PORT = "/dev/ttyUSB1"
BAUD = 115200

SOUND_DEVICE = 8
SAMPLE_RATE = 48000

SMOOTHING_WINDOW = 0.5
ATTACK_TIME = 0.1
RELEASE_TIME = 0.8

SATURATION_BOOST = 2.0
GRAY_SUPPRESSION = 0.3

MAX_OUTPUT = 255
COLOR_LERP = 0.3

ser = serial.Serial(PORT, BAUD, timeout=0)

audio_level = 0.0
smoothed_audio = 0.0
last_time = time.time()

audio_history = deque(maxlen=int(SAMPLE_RATE * SMOOTHING_WINDOW / 1024))

prev_r, prev_g, prev_b = 128.0, 128.0, 128.0


def get_brightness():
    global smoothed_audio

    brightness = int(smoothed_audio * 255)

    return max(0, min(255, brightness))


def audio_callback(indata, frames, time_info, status):
    global audio_level, smoothed_audio, last_time, audio_history

    if status:
        print(f"Audio status: {status}")

    volume = np.sqrt(np.mean(indata.astype(np.float32) ** 2))

    audio_level = min(volume * 10, 1.0)

    audio_history.append(audio_level)

    if len(audio_history) > 0:
        rms_level = np.sqrt(np.mean(np.array(audio_history) ** 2))
    else:
        rms_level = audio_level

    current_time = time.time()
    dt = current_time - last_time
    last_time = current_time

    if 0 < dt < 0.1:
        if rms_level > smoothed_audio:
            alpha = 1.0 - np.exp(-dt / ATTACK_TIME)
        else:
            alpha = 1.0 - np.exp(-dt / RELEASE_TIME)

        smoothed_audio += alpha * (rms_level - smoothed_audio)


def get_rgb():
    data = subprocess.check_output(["grim", "-t", "ppm", "-"])

    header_end = 0
    newline_count = 0

    for i, byte in enumerate(data):
        if byte == 10:
            newline_count += 1

            if newline_count == 3:
                header_end = i + 1
                break

    pixels = np.frombuffer(data[header_end:], dtype=np.uint8)

    pixels = pixels[:len(pixels) - (len(pixels) % 3)]

    pixels = pixels.reshape((-1, 3)).astype(np.float32)

    r = pixels[:, 0]
    g = pixels[:, 1]
    b = pixels[:, 2]

    max_rgb = np.maximum(np.maximum(r, g), b)
    min_rgb = np.minimum(np.minimum(r, g), b)

    saturation = (max_rgb - min_rgb) / (max_rgb + 0.001)

    saturation_weight = saturation**GRAY_SUPPRESSION

    mean_r = np.average(r, weights=saturation_weight)
    mean_g = np.average(g, weights=saturation_weight)
    mean_b = np.average(b, weights=saturation_weight)

    rgb = np.array([mean_r, mean_g, mean_b])

    gray = np.mean(rgb)

    rgb = gray + (rgb - gray) * SATURATION_BOOST

    rgb = np.clip(rgb, 0, MAX_OUTPUT)

    return tuple(rgb.astype(int))


stream = sd.InputStream(
    device=SOUND_DEVICE,
    channels=2,
    samplerate=SAMPLE_RATE,
    callback=audio_callback,
    blocksize=1024,
)

stream.start()

print("Ambient light system running...")
print(f"Saturation boost: {SATURATION_BOOST}x, Gray suppression: {GRAY_SUPPRESSION}")

try:
    while True:
        try:
            r, g, b = get_rgb()

            brightness = get_brightness()

            prev_r = prev_r + (r - prev_r) * COLOR_LERP
            prev_g = prev_g + (g - prev_g) * COLOR_LERP
            prev_b = prev_b + (b - prev_b) * COLOR_LERP

            r_out = int(prev_r)
            g_out = int(prev_g)
            b_out = int(prev_b)

            output = f"{r_out} {g_out} {b_out} {brightness}\n"

            print(output.strip())

            ser.write(output.encode())

        except Exception as e:
            print(f"Got an exception: {e}")

except KeyboardInterrupt:
    print("\nShutting down...")

    stream.stop()
    stream.close()

    ser.close()

    print("Done!")
