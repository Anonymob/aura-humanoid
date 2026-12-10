# AURA — Conversational AI Humanoid

> Bringing intelligence, expression and human–robot interaction to life.

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Jetson%20Nano-76B900?logo=nvidia&logoColor=white)
![Status](https://img.shields.io/badge/Status-Research%20prototype-orange)
![Version](https://img.shields.io/badge/Release-v0.1.0-blue)

<p align="center"><img src="docs/media/head.jpg" width="65%" alt="Original 3D-printed humanoid head in the college robotics laboratory"></p>

AURA is an independent student humanoid robotics project combining a 3D-printed InMoov mechanical platform with NVIDIA Jetson Nano, conversational AI, synthesized speech and expressive motion. The original second-year college prototype was built to converse and respond with lifelike movements. This repository reconstructs its software as a modular Python reference implementation, with explicit separation between AI dialogue and actuator control.

**Mechanical design credit:** [InMoov](https://inmoov.fr/) by **Gaël Langevin**. The printed hardware is not an original AURA design; no InMoov STL/CAD files or software are redistributed. See [attribution and provenance](ATTRIBUTION.md) for licensing boundaries and the original team contributions.

## Original contribution

- Jetson Nano system setup and embedded compute integration.
- Google Gemini conversational AI integration.
- Jaw movement programming and other expressive robotic actions.
- Team-built physical humanoid based on InMoov parts.

The software in this repository is newly reconstructed with AI assistance from the project author's description; it is not the recovered second-year firmware. The following proposed architecture and features should not be presented as historical implementation details without verification.

## Prototype gallery

<table><tr><td align="center"><img src="docs/media/hands.jpg" width="280" alt="Original articulated hands"><br>Articulated hand assemblies</td><td align="center"><img src="docs/media/mechanical-assemblies.jpg" width="380" alt="Original mechanical assemblies"><br>Printed joint assemblies</td></tr></table>

Original supplied prototype recordings: [Clip 1 (17 seconds)](docs/media/prototype-clip-1.mp4) · [Clip 2 (7 seconds)](docs/media/prototype-clip-2.mp4). These are documentation of the original build, not recordings of the reconstructed software. Verify team and recording permissions before public publication.

## Features in this reconstruction

| Module | Implementation | Validation status |
| --- | --- | --- |
| Conversation | Gemini REST client, bounded history | Mock-tested; live API requires credentials |
| Voice input | Operator-triggered WAV recording + Gemini transcription | Payload mock-tested; mic/API untested |
| Speech | Local eSpeak WAV synthesis; optional ALSA playback | Synthesis exercised; actual playback untested |
| Jaw animation | RMS amplitude, smoothing, rate-limited setpoints | Synthetic audio and simulation tested |
| Gestures | Nod, look left/right, wave, grip, idle, neutral | Simulation; no physical verification |
| Motion backend | Simulation + optional calibrated PCA9685 | Simulation tested; I2C hardware untested |
| Vision | Local USB camera face presence preview | Implemented; camera untested |

There is no walking, balance control, face identity recognition, or autonomous motion policy. Gemini inference is cloud-based; the Jetson hosts the control application, not the Gemini model weights. Offline mode is a deterministic test double.

## Architecture

```mermaid
flowchart TD
  Input[Text or push-to-talk] --> Dialogue[Gemini conversation adapter]
  Dialogue <--> Cloud[Gemini API]
  Dialogue --> TTS[Local WAV synthesis]
  TTS --> Audio[Speaker playback]
  TTS --> Jaw[Audio envelope / jaw animation]
  Operator[Explicit local operator gestures] --> Motion[Bounded motion controller]
  Jaw --> Motion
  Motion --> Sim[Simulation default]
  Motion --> PWM[Optional calibrated PCA9685]
```

See [architecture](docs/architecture.md), [hardware commissioning](docs/hardware.md) and [security and safety](SECURITY.md).

## Quick start on Linux

Run from the repository root. Core Python code has no pip dependencies. Install eSpeak for synthesis and ALSA for actual recording/playback. For Arch Linux:

```bash
sudo pacman -S --needed espeak-ng alsa-utils
python -m unittest discover -s tests -v
python -m aura --tts espeak-ng demo
python -m aura gesture nod
python -m aura --tts espeak-ng --audible say 'Hello, I am AURA.'
```

On Ubuntu/Debian, use `sudo apt install espeak alsa-utils`, and omit `--tts espeak-ng` if the binary is `espeak`. All commands simulate servo output unless you explicitly arm calibrated hardware. The `demo` command generates actual speech WAV and animates simulated joints, but plays no audio unless `--audible` is provided.

## Conversational AI

Offline test mode:

```bash
python -m aura --tts espeak-ng chat
```

For cloud conversations, create a Gemini Developer API key in [Google AI Studio](https://aistudio.google.com/apikey), and select a currently available model supporting `generateContent` from [the model catalog](https://ai.google.dev/gemini-api/docs/models). No model ID is hardcoded so you can update it when availability changes. In a Bash shell:

```bash
read -rsp 'Gemini API key: ' GEMINI_API_KEY; echo
export GEMINI_API_KEY
read -rp 'Available Gemini model ID (without models/): ' GEMINI_MODEL
export GEMINI_MODEL
python -m aura --tts espeak-ng --audible chat --gemini
```

For voice input, add `--voice` to enable `/listen` (a five-second recording by default):

```bash
python -m aura --tts espeak-ng --audible chat --gemini --voice
```

Use `/gesture nod`, `/gesture wave`, `/gesture idle` or `/gesture neutral` for operator-controlled animation, `/stop` or `/quit` to exit. Ctrl-C interrupts the application. Voice input and conversation text are sent to Google with cloud mode enabled. Get consent from participants and do not record sensitive conversations. No API keys are stored in this repository.

## Optional camera preview

On a modern development machine with a supported Python version and graphical session:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-vision.txt
python -m aura camera --source 0
```

Press `q` to exit. This detects face presence using an OpenCV cascade and displays boxes; it does not identify people, record footage, or move the robot. On Nano use the distro OpenCV installation instead.

## Jetson hardware deployment

Read [hardware commissioning](docs/hardware.md) before connecting any actuator. The sample configuration is intentionally uncalibrated; `--hardware` refuses it. The optional PCA9685 adapter is a proposed reconstruction, not verified original wiring. A dedicated servo supply, mechanical limits, guarding, and independent physical cutoff are mandatory. Start from a supported neutral pose, calibrate individually and test unloaded. Do not operate near people or unattended. The Nano's JetPack 4 stack is end-of-life; use an isolated network and maintained systems where possible.

## Repository layout

```text
aura/                 # CLI, conversation, audio, motion, gestures, camera
config/               # Simulation and uncalibrated hardware template
docs/                 # Architecture, commissioning, original media
tests/                # Automated core tests
.github/workflows/    # CI on push and pull request
ATTRIBUTION.md        # Original contributions and InMoov credit
SECURITY.md           # Physical and software safety boundaries
```

## Development and roadmap

Run `python -m unittest discover -s tests -v` before commits. CI is configured for Python 3.10, 3.12 and 3.13; hosted CI results depend on publication. Next steps: review original hardware mappings, test live Gemini, measure audio-motion latency, validate physical actuators, extend left-hand mapping, then investigate secure camera-to-gaze and offline speech. No accuracy or latency metrics are claimed.

## Attribution and rights

Independent student project using InMoov mechanical assets by Gaël Langevin under the original applicable attribution/non-commercial terms. Original prototype and team contributions are distinguished from reconstructed source. No source-code license is assigned until the author/team confirms rights and chooses a license. See [ATTRIBUTION.md](ATTRIBUTION.md).
