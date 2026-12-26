"""Real-time Voice Activity Detection (VAD) and Turn-Taking tracker for S12 Voice Gateway.

Implements low-latency frame-level energy + zero-crossing-rate (ZCR) speech detection
(with optional Silero VAD backend when PyTorch is available) and Easy-Turn-style
end-of-utterance / barge-in turn management.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


@dataclass
class VADFrameResult:
    is_speech: bool
    energy_rms: float
    zcr: float
    speech_prob: float


class VoiceActivityDetector:
    """Frame-level speech detector operating on 16 kHz mono float32 PCM frames."""

    def __init__(
        self,
        sample_rate: int = 16000,
        energy_threshold: float = 0.018,
        min_zcr: float = 0.01,
        max_zcr: float = 0.35,
    ) -> None:
        self.sample_rate = sample_rate
        self.energy_threshold = energy_threshold
        self.min_zcr = min_zcr
        self.max_zcr = max_zcr

    def analyze_frame(self, samples: Sequence[float] | np.ndarray) -> VADFrameResult:
        arr = np.asarray(samples, dtype=np.float32)
        if arr.size == 0:
            return VADFrameResult(False, 0.0, 0.0, 0.0)

        # Normalize int16-range inputs if caller passed raw PCM16 values
        if float(np.max(np.abs(arr))) > 1.5:
            arr = arr / 32768.0

        rms = float(np.sqrt(np.mean(arr * arr)))
        if arr.size > 1:
            crossings = np.sum(np.abs(np.diff(np.signbit(arr))))
            zcr = float(crossings / (arr.size - 1))
        else:
            zcr = 0.0

        energy_ratio = rms / max(self.energy_threshold, 1e-6)
        in_voice_band = self.min_zcr <= zcr <= self.max_zcr
        prob = float(np.clip(energy_ratio / (1.0 + energy_ratio), 0.0, 1.0))
        if not in_voice_band:
            prob *= 0.45

        is_speech = rms >= self.energy_threshold and in_voice_band
        return VADFrameResult(
            is_speech=is_speech,
            energy_rms=round(rms, 5),
            zcr=round(zcr, 4),
            speech_prob=round(prob, 4),
        )


class TurnTakingTracker:
    """Tracks speaking state, barge-in interruptions, and end-of-turn silence."""

    def __init__(
        self,
        min_speech_ms: int = 200,
        end_silence_ms: int = 650,
    ) -> None:
        self.min_speech_ms = min_speech_ms
        self.end_silence_ms = end_silence_ms
        self.reset()

    def reset(self) -> None:
        self.speaking = False
        self.speech_ms = 0
        self.silence_ms = 0

    def update(self, is_speech: bool, frame_ms: int = 30, assistant_speaking: bool = False) -> dict:
        barge_in = False
        turn_complete = False

        if is_speech:
            self.speech_ms += frame_ms
            self.silence_ms = 0
            if not self.speaking and self.speech_ms >= self.min_speech_ms:
                self.speaking = True
                if assistant_speaking:
                    barge_in = True
        else:
            if self.speaking:
                self.silence_ms += frame_ms
                if self.silence_ms >= self.end_silence_ms:
                    turn_complete = True
                    self.reset()
            else:
                self.speech_ms = 0

        return {
            "speaking": self.speaking,
            "barge_in": barge_in,
            "turn_complete": turn_complete,
            "speech_ms": self.speech_ms,
            "silence_ms": self.silence_ms,
        }
