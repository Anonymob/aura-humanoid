# Software architecture

```mermaid
flowchart LR
  U[Text or push-to-talk] --> C[Conversation adapter]
  C <--> G[Gemini Developer API]
  C --> T[Local eSpeak WAV synthesis]
  T --> A[ALSA playback]
  T --> E[RMS envelope and smoothing]
  E --> M[Normalized joint controller]
  O[Explicit operator gestures] --> P[Allowlisted timed poses]
  P --> M
  M --> S[Simulation default]
  M --> H[Optional calibrated PCA9685]
  V[USB camera] --> F[Local face preview only]
```

## Conversation
`aura/conversation.py` constructs REST JSON, keeps at most six user/assistant turns, validates model IDs, bounds inputs/outputs, and separates cloud inference from actuation. Push-to-talk uses a bounded WAV recording and a transcription request before a conversation request. The mock backend is scripted, not a local LLM. No automatic speech recording, tools or model-selected gestures.

## Speech-to-jaw algorithm
Render a mono PCM WAV with local eSpeak. For each ~40 ms frame, compute `rms = sqrt(mean(sample^2)) / 32768`. Subtract a noise floor, multiply by gain, clamp to [0,1], then smooth using attack 0.65 and release 0.42. Map amplitude to a fraction of the calibrated jaw opening range, apply per-joint slew limits and schedule against monotonic time. Return to neutral on successful completion. On interruption attempt PWM disable. Playback uses ALSA; startup latency and physical dynamics are unmeasured. This is amplitude-driven animation, not phoneme/viseme lip sync.

## Motion
`Joint` maps normalized values to calibrated pulses, including reversed orientation. `Motion` rate-limits software setpoints (0.7 normalized units/s by default), validates poses, and dispatches to either simulation or the optional 50 Hz I2C driver. No encoder or torque feedback. `gestures.py` contains local, bounded time/pose sequences; operator commands are never taken from Gemini outputs. Stop disables output until process restart. `camera.py` displays face boxes without recording, recognition or motion linkage.

## Future work
Measured lip sync and latency; calibrated joint feedback; independent hardware watchdog and emergency stop; additional channels and left-hand mapping; validated camera-to-gaze control; offline speech and local language models; privacy and adversarial evaluation. These are proposed extensions, not implemented features.
