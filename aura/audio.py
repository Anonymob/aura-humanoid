"""WAV speech synthesis and audio amplitude driven jaw animation."""
import array
import math
import os
import subprocess
import sys
import tempfile
import wave


def envelope(path, frame_ms=40, noise_floor=.025, gain=4.0):
    if not 20 <= frame_ms <= 100:
        raise ValueError('Frame must be 20–100 ms')
    values = []
    with wave.open(str(path), 'rb') as wav:
        if wav.getsampwidth() != 2 or wav.getnchannels() != 1 or not 8000 <= wav.getframerate() <= 48000:
            raise ValueError('Expected mono 16-bit PCM WAV, 8–48 kHz')
        if wav.getnframes() > 120 * wav.getframerate():
            raise ValueError('Audio exceeds 120 second limit')
        count = max(1, int(wav.getframerate() * frame_ms / 1000.0))
        interval = count / float(wav.getframerate())
        smooth = 0.0
        while True:
            raw = wav.readframes(count)
            if not raw:
                break
            samples = array.array('h', raw)
            if sys.byteorder != 'little':
                samples.byteswap()
            rms = math.sqrt(sum(x * x for x in samples) / float(len(samples))) / 32768.0
            target = min(1.0, max(0.0, (rms - noise_floor) * gain))
            alpha = .65 if target > smooth else .42
            smooth += alpha * (target - smooth)
            values.append(smooth)
    return interval, values


def synthesize(text, path, engine='espeak'):
    # No shell, no SSML, no interpretation of generated text as command options.
    subprocess.run([engine, '-s', '150', '-w', str(path), '--stdin'],
                   input=text[:1200].encode('utf-8'), check=True, timeout=30)


def record(seconds=5, device='default'):
    if type(seconds) is not int or not 1 <= seconds <= 15:
        raise ValueError('Recording length must be 1–15 seconds')
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'input.wav')
        subprocess.run(['arecord', '-q', '-D', device, '-f', 'S16_LE', '-r', '16000', '-c', '1',
                        '-d', str(seconds), '-t', 'wav', path], check=True, timeout=seconds + 5)
        with open(path, 'rb') as stream:
            return stream.read(1024 * 1024 + 1)


def speak(text, motion, audible=False, engine='espeak'):
    """Drive jaw from precomputed audio frames; playback latency is not calibrated."""
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'speech.wav')
        synthesize(text, path, engine)
        interval, levels = envelope(path)
        player = None
        try:
            if audible:
                player = subprocess.Popen(['aplay', '-q', path])
            start = motion.clock()
            for i, level in enumerate(levels):
                if player is not None and player.poll() is not None:
                    if player.returncode != 0:
                        raise RuntimeError('Audio playback failed')
                    break
                delay = start + i * interval - motion.clock()
                if delay > 0:
                    motion.sleep(delay)
                # Keep half-open maximum within the already calibrated physical envelope.
                motion.set('jaw', motion.joints['jaw'].neutral + level * .65 * (1 - motion.joints['jaw'].neutral))
            if player is not None:
                if player.wait(timeout=3) != 0:
                    raise RuntimeError('Audio playback failed')
        except BaseException:
            motion.stop()
            raise
        finally:
            if player is not None and player.poll() is None:
                player.terminate()
                try:
                    player.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    player.kill()
                    player.wait()
        motion.pose({'jaw': motion.joints['jaw'].neutral}, 1.5)
        return len(levels)
