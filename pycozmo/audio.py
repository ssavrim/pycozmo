"""

Cozmo audio encoding. See docs/audio.md for the sample format and rate.

"""

import struct
import subprocess
import tempfile
import wave
import time
from pathlib import Path

import numpy as np

from .logger import logger
from . import protocol_encoder


__all__ = [
    "SAMPLES_PER_FRAME",
    "SAMPLE_RATE",

    "load_wav",
    "decode_wem",
    "load_wem",
    "encode_pcm",
    "synthesize_speech",
    "encode_sample",
    "u_law_decoding",
    "cozmo_to_pcm",
]


#: Number of samples in an OutputAudio packet.
SAMPLES_PER_FRAME = 744
#: Audio sample rate - one OutputAudio packet per 30 Hz animation frame.
SAMPLE_RATE = 22320


def load_wav(filename: str) -> list[protocol_encoder.OutputAudio]:
    """ Load a 16-bit WAVE file into a list of OutputAudio packets, mixing channels and resampling as needed. """

    start_time = time.perf_counter()

    with wave.open(filename, "r") as w:
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        if sampwidth != 2 or framerate not in (22050, SAMPLE_RATE, 48000):
            raise ValueError('Invalid audio format, only 16 bit samples are supported, ' +
                             'with 22050Hz, 22320Hz or 48000Hz frame rates.')

        channels = w.getnchannels()
        # WAVE PCM is little-endian. Mix channels in floating point, so that adding them cannot overflow.
        samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        mixed = samples.reshape(-1, channels).mean(axis=1)
        mixed = _resample(mixed, framerate)
        pcm = np.clip(np.rint(mixed), -32768, 32767).astype(np.int16)

    pkts = encode_pcm(pcm)

    logger.debug("Loaded WAVE file in {:.02f} s.".format(time.perf_counter() - start_time))

    return pkts


def encode_pcm(pcm: np.ndarray) -> list[protocol_encoder.OutputAudio]:
    """
    Encode mono 16-bit PCM at SAMPLE_RATE into OutputAudio packets, one per animation frame. The last packet is
    padded with silence.
    """
    samples = np.asarray(pcm, dtype=np.int32)
    # Vectorized encode_sample().
    magnitude = np.minimum(np.abs(samples), 32767) >> 4
    # frexp() gives the bit length of positive integers, and 0 for 0.
    exponent = np.maximum(0, np.frexp(magnitude)[1] - 4)
    mantissa = (magnitude >> np.maximum(0, exponent - 1)) & 0x0f
    sign = np.where((samples < 0) & (magnitude > 0), 0x80, 0)
    encoded = (sign | (exponent << 4) | mantissa).astype(np.uint8)
    pkts = []
    for offset in range(0, len(encoded), SAMPLES_PER_FRAME):
        frame = bytearray(SAMPLES_PER_FRAME)  # 0x00 is silence.
        chunk = encoded[offset:offset + SAMPLES_PER_FRAME]
        frame[:len(chunk)] = chunk.tobytes()
        pkts.append(protocol_encoder.OutputAudio(samples=frame))
    return pkts


def _resample(samples: np.ndarray, source_rate: int) -> np.ndarray:
    """
    Resample mono PCM to SAMPLE_RATE with a windowed sinc low-pass filter.

    A single time base is kept across the whole file, so packet boundaries do not introduce discontinuities.
    Blocks bound the filter memory.
    """
    if not len(samples) or source_rate == SAMPLE_RATE:
        return samples
    count = (len(samples) * SAMPLE_RATE + source_rate - 1) // source_rate
    output = np.empty(count)
    radius = 32
    cutoff = min(1.0, SAMPLE_RATE / source_rate)
    taps = np.arange(-radius + 1, radius + 1)
    for start in range(0, count, 4096):
        end = min(start + 4096, count)
        positions = np.arange(start, end) * (source_rate / SAMPLE_RATE)
        indices = np.floor(positions).astype(np.int64)[:, None] + taps
        distances = positions[:, None] - indices
        window = 0.5 + 0.5 * np.cos(np.pi * distances / radius)
        weights = cutoff * np.sinc(cutoff * distances) * window
        weights /= weights.sum(axis=1)[:, None]
        values = samples[np.clip(indices, 0, len(samples) - 1)]
        output[start:end] = (values * weights).sum(axis=1)
    return output


def bytes_to_cozmo(byte_string: bytes, rate_correction: int, channels: int) -> bytearray:
    """
    Encode up to 744 little-endian 16-bit PCM frames into an OutputAudio payload, padding with silence.

    Channels are mixed and every rate_correction-th frame is kept, without filtering. Use load_wav() for proper
    resampling.
    """
    if channels < 1 or rate_correction < 1:
        raise ValueError("channels and rate_correction must be positive.")
    if len(byte_string) % (2 * channels):
        raise ValueError("Incomplete PCM frame.")
    pcm = struct.unpack("<{}h".format(len(byte_string) // 2), byte_string)
    stride = channels * rate_correction
    if (len(pcm) + stride - 1) // stride > SAMPLES_PER_FRAME:
        raise ValueError("Too many samples for one OutputAudio packet.")
    out = bytearray(SAMPLES_PER_FRAME)  # 0x00 is silence.
    for i, offset in enumerate(range(0, len(pcm), stride)):
        sample = int(sum(pcm[offset:offset + channels]) / channels)
        out[i] = encode_sample(sample)
    return out


def encode_sample(sample: int) -> int:
    """
    Encode a signed 16-bit PCM sample for Cozmo's 12-bit DAC.

    The encoded byte has a sign bit, 3 exponent bits and 4 mantissa bits. Unlike G.711 u-law, there is no bias or
    complement. The magnitude is truncated toward zero.
    """
    magnitude = min(abs(int(sample)), 32767) >> 4
    exponent = max(0, magnitude.bit_length() - 4)
    mantissa = (magnitude >> max(0, exponent - 1)) & 0x0f
    sign = 0x80 if sample < 0 and magnitude else 0
    return sign | (exponent << 4) | mantissa


def u_law_decoding(code: int) -> int:
    """ Decode one byte of robot audio to a 16-bit PCM sample.

    Inverse of :func:`encode_sample`: the sample is reconstructed at the middle of the
    magnitude interval that the code covers, so encoding the result gives the code back
    (except for 0x80, a negative zero that encode_sample() never produces).
    """
    if not 0 <= code <= 0xff:
        raise ValueError("Audio code must be a byte")
    segment = (code >> 4) & 0x07
    mantissa = code & 0x0f
    if segment == 0:
        magnitude = (mantissa << 4) + 8
    else:
        magnitude = ((0x10 | mantissa) << (segment + 3)) + (1 << (segment + 2))
    return -magnitude if code & 0x80 else magnitude


_U_LAW_DECODING_TABLE = np.array([u_law_decoding(code) for code in range(256)], dtype=np.int16)


def cozmo_to_pcm(samples: bytes) -> np.ndarray:
    """ Decode robot audio bytes (e.g. ``OutputAudio.samples``) to 16-bit PCM samples. """
    return _U_LAW_DECODING_TABLE[np.frombuffer(bytes(samples), dtype=np.uint8)]


def decode_wem(data: bytes) -> tuple[np.ndarray, int]:
    """
    Decode a WWise WEM file (IMA ADPCM or Vorbis) to mono float32 samples, in the 16-bit range, and its sample rate.

    WWise Vorbis needs the codebooks that ``pycozmo_resources download`` fetches; ``AudioKineticIOError`` names that
    command when they are missing. Data that cannot be decoded raises ``ValueError``.
    """
    from .audiokinetic import exception, wem
    try:
        w = wem.load(data)
        samples = w.decode()
    except (exception.AudioKineticFormatError, struct.error) as e:
        raise ValueError("WEM decoding failed: {}".format(e)) from e
    mixed: np.ndarray = samples.astype(np.float32).mean(axis=1, dtype=np.float32)
    return mixed, w.sample_rate


def load_wem(filename: str, max_seconds: float = 60.0) -> list[protocol_encoder.OutputAudio]:
    """
    Load a WWise WEM file into a list of OutputAudio packets, mixing channels and resampling as needed.

    ``max_seconds`` bounds the length of the audio. See ``decode_wem()`` for the codebooks and errors.
    """
    if max_seconds <= 0:
        raise ValueError("max_seconds must be positive")
    with open(filename, "rb") as f:
        samples, rate = decode_wem(f.read())
    if len(samples) > rate * max_seconds:
        raise ValueError("Unsupported decoded audio duration")
    pcm = np.clip(np.rint(_resample(samples, rate)), -32768, 32767).astype("<i2")
    return [protocol_encoder.OutputAudio(samples=bytes_to_cozmo(pcm[i:i + SAMPLES_PER_FRAME].tobytes(), 1, 1))
            for i in range(0, len(pcm), SAMPLES_PER_FRAME)]


def _load_resampled_wav(filename: Path, max_seconds: float) -> list[protocol_encoder.OutputAudio]:
    """Convert a bounded 16-bit mono/stereo WAV to 22,050 Hz audio packets."""
    with wave.open(str(filename), "rb") as source:
        width, channels, rate, count = (source.getsampwidth(), source.getnchannels(),
                                        source.getframerate(), source.getnframes())
        if width != 2 or channels not in (1, 2) or rate <= 0 or count > rate * max_seconds:
            raise ValueError("Unsupported decoded audio format or duration")
        raw = source.readframes(count)
    if len(raw) != count * channels * width:
        raise ValueError("Incomplete decoded audio")
    samples = np.frombuffer(raw, dtype="<i2").reshape(-1, channels).astype(np.float32).mean(axis=1)
    if rate != 22050 and len(samples):
        positions = np.arange(round(len(samples) * 22050 / rate)) * rate / 22050
        samples = np.interp(positions, np.arange(len(samples)), samples).astype(np.float32)
    pcm = np.clip(samples, -32768, 32767).astype("<i2").tobytes()
    return [protocol_encoder.OutputAudio(samples=bytes_to_cozmo(pcm[i:i + 1488], 1, 1))
            for i in range(0, len(pcm), 1488)]


def synthesize_speech(text: str, *, voice: str = "en", words_per_minute: int = 175,
                      executable: str = "espeak-ng") -> list[protocol_encoder.OutputAudio]:
    """Synthesize speech with a separately installed eSpeak NG executable.

    The generated audio is converted to Cozmo packets. No voice data or eSpeak
    binaries are included. The generated clip is limited to 60 seconds.
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:  # type: ignore[redundant-expr]
        raise ValueError("Text must contain 1 to 2000 characters")
    if (not isinstance(voice, str) or not voice  # type: ignore[redundant-expr]
            or len(voice) > 64 or voice.startswith('-')):
        raise ValueError("Invalid voice")
    if (isinstance(words_per_minute, bool) or not isinstance(words_per_minute, int)  # type: ignore[redundant-expr]
            or not 80 <= words_per_minute <= 450):
        raise ValueError("Speech rate must be an integer from 80 to 450 words per minute")
    with tempfile.TemporaryDirectory(prefix="pycozmo-speech-") as tmp:
        wav_path = Path(tmp) / "speech.wav"
        try:
            subprocess.run([executable, "-v", voice, "-s", str(words_per_minute),
                            "-w", str(wav_path), "--stdin"], input=text.encode("utf-8"),
                           check=True, timeout=20, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except FileNotFoundError as exc:
            raise ValueError("eSpeak NG executable not found") from exc
        except (subprocess.SubprocessError, OSError) as exc:
            raise ValueError("Speech synthesis failed") from exc
        return _load_resampled_wav(wav_path, max_seconds=60.0)
