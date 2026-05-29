import sounddevice as sd
import numpy as np

print("All input devices:")
print(sd.query_devices())
print(f"\nDefault input: {sd.query_devices(kind='input')['name']}")

print("\nRecording 3 seconds — speak normally...")
audio = sd.rec(int(3 * 16000), samplerate=16000,
               channels=1, dtype='float32')
sd.wait()

rms = np.sqrt(np.mean(audio ** 2))
print(f"\nRMS energy captured: {rms:.5f}")

if rms < 0.001:
    print("PROBLEM: Mic not picking up anything.")
    print("Fix: Check Windows Settings → Privacy → Microphone → allow apps")
    print("Or run: pip install sounddevice --upgrade")
elif rms < 0.008:
    print("LOW: Mic working but quiet. Speak louder or move closer.")
else:
    print("GOOD: Mic working fine.")