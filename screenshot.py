import subprocess
import numpy as np

def take_screenshot():
    data = subprocess.check_output(["grim", "-t", "ppm", "-"])

    header_end = 0
    newlines = 0

    for i, b in enumerate(data):
        if b == 10:
            newlines += 1
            if newlines == 3:
                header_end = i + 1
                break

    pixels = np.frombuffer(data[header_end:], dtype=np.uint8)

    pixels = pixels[:len(pixels) - (len(pixels) % 3)]
    pixels = pixels.reshape((-1, 3))

    return pixels
