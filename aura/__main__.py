"""AURA CLI. Simulation by default; explicit hardware and cloud opt-in."""
import argparse
import os
import signal
import sys
import subprocess
from .motion import load_joints, Motion, Simulation, PCA9685
from .gestures import GESTURES, perform
from .conversation import Gemini, Offline
from .audio import speak, record


def interrupted(signum, frame):
    raise KeyboardInterrupt


def main(argv=None):
    parser = argparse.ArgumentParser(description='AURA humanoid control')
    parser.add_argument('--config', default='config/simulation.json')
    parser.add_argument('--hardware', action='store_true', help='Enable calibrated hardware (requires physical stop)')
    parser.add_argument('--i2c-bus', type=int, default=1)
    parser.add_argument('--i2c-address', type=lambda x: int(x, 0), default=0x40)
    parser.add_argument('--verbose', action='store_true')
    parser.add_argument('--audible', action='store_true', help='Play synthesized speech using ALSA')
    parser.add_argument('--tts', default='espeak', choices=['espeak', 'espeak-ng'])
    subs = parser.add_subparsers(dest='command')
    subs.add_parser('demo')
    p = subs.add_parser('gesture'); p.add_argument('name', choices=sorted(GESTURES) + ['neutral'])
    p = subs.add_parser('say'); p.add_argument('text')
    p = subs.add_parser('chat'); p.add_argument('--gemini', action='store_true'); p.add_argument('--voice', action='store_true'); p.add_argument('--seconds', type=int, default=5); p.add_argument('--device', default='default')
    p = subs.add_parser('camera'); p.add_argument('--source', type=int, default=0)
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help(); return 0
    if args.command == 'camera':
        if args.hardware:
            parser.error('Camera preview never drives hardware')
        from .camera import preview
        preview(args.source); return 0
    if args.command == 'chat' and args.voice and not args.gemini:
        parser.error('Voice input requires explicit --gemini (audio sent to Google)')
    if args.command == 'demo' and args.hardware:
        parser.error('Demo is simulation only; calibrate and test individual gestures separately')
    joints = load_joints(args.config)
    if args.hardware and not all(j.calibrated for j in joints.values()):
        parser.error('Hardware refused: each configured joint must be individually calibrated')
    if args.hardware:
        if not sys.stdin.isatty():
            parser.error('Hardware requires an interactive operator')
        if input('Place every configured joint at neutral, clear the workspace, verify physical power cutoff. Type ARM: ') != 'ARM':
            return 1
    backend = PCA9685(args.i2c_bus, args.i2c_address) if args.hardware else Simulation(args.verbose)
    motion = Motion(joints, backend)
    def say(text):
        print('AURA: ' + text)
        frames = speak(text, motion, args.audible, args.tts)
        print('Speech envelope: {} frames'.format(frames))
    try:
        if args.command == 'demo':
            say(Offline().ask('Introduce yourself.'))
            perform(motion, 'nod')
            perform(motion, 'look-left')
            perform(motion, 'wave')
            print('Simulation writes:', backend.writes)
        elif args.command == 'gesture':
            perform(motion, args.name)
            print('Gesture complete:', args.name)
        elif args.command == 'say':
            say(args.text)
        elif args.command == 'chat':
            ai = Gemini(os.getenv('GEMINI_API_KEY'), os.getenv('GEMINI_MODEL')) if args.gemini else Offline()
            print('Cloud conversation enabled.' if args.gemini else 'Offline scripted simulation.')
            if args.voice:
                print('Microphone audio and conversation text go to Google; obtain consent. Enter /listen to record.')
            print('Commands: /quit, /stop, /gesture NAME, /listen (voice only). Ctrl-C stops and exits.')
            while True:
                text = input('You: ').strip()
                if text in ('/quit', '/stop'):
                    break
                if text.startswith('/gesture '):
                    perform(motion, text.split(' ', 1)[1]); continue
                if text == '/listen':
                    if not args.voice:
                        print('Voice input not enabled.'); continue
                    text = ai.transcribe(record(args.seconds, args.device))
                    print('Transcript:', text)
                    if text.lower() == '[inaudible]':
                        continue
                    # Transcripts are data only, never parsed as local commands.
                if text:
                    say(ai.ask(text))
    except (KeyboardInterrupt, EOFError):
        print('\nStopping; disabling PWM output.')
        return 130
    finally:
        try:
            motion.stop()
        finally:
            if args.hardware:
                backend.close()
    return 0


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupted)
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, KeyError, subprocess.SubprocessError) as exc:
        print('Error: {}'.format(exc), file=sys.stderr)
        sys.exit(1)
