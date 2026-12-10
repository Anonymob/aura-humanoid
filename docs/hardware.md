# Jetson Nano setup and hardware commissioning

## Known vs proposed
The original student prototype used a Jetson Nano, Gemini and expressive servo-driven mechanisms. Exact board revision, original control electronics, wiring, joint travel and servo part numbers were not supplied. This guide proposes one dedicated PCA9685 16-channel PWM board for a subset of joints, not a claim about the original wiring. The left hand is shown in the media but left-hand actuation is not implemented in the sample mapping. Add further hardware only after validating an appropriate driver and independent stop.

## Platform
Original Nano uses the JetPack 4 family, whose final release is 4.6.6: [NVIDIA release](https://developer.nvidia.com/jetpack-sdk-466), [EOL announcement](https://forums.developer.nvidia.com/t/announcing-end-of-life-for-nvidia-jetpack-4-with-the-release-of-jetpack-4-6-6/314409). Follow NVIDIA's instructions for the exact module/carrier and back up the existing SD card before modifying it. The implementation avoids modern SDK dependencies and uses Python standard library APIs compatible in design with Python 3.6+, but only the development interpreter was exercised locally. Legacy CA certificates/TLS may fail; never disable TLS verification. Use a maintained host if needed. For cloud access check the board clock, CA certificates, DNS and networking.

On a supported Ubuntu-based Jetson image:

```bash
sudo apt update
sudo apt install espeak alsa-utils python3-smbus i2c-tools
python3 --version
python3 -m unittest discover -s tests -v
arecord -l
aplay -l
ls /dev/i2c-*
```

For optional local camera preview, install the distro OpenCV Python binding and cascade data if available (`python3-opencv`, `opencv-data`). Use an attached USB/UVC camera with a graphical session; CSI/GStreamer camera support is not implemented in the preview.

## Suggested hardware connections (verify against board schematics)
- Jetson I2C SDA/SCL and GND to PCA9685 SDA/SCL and GND; use compatible 3.3 V logic. Verify pull-ups and exact Jetson header pins/bus in the carrier documentation.
- PCA9685 logic VCC at a compatible 3.3 V; dedicated regulated servo supply on V+ sized for measured current and the servo ratings. Never power motors from the Jetson header. Common reference ground, suitable fusing and current limiting are required.
- Physical cutoff for servo V+ and an independent output-enable/disable arrangement. Keep outputs disabled and servo power off during initialization and wiring. Use a dedicated board; the driver disables all 16 channels.
- Nominal frequency is 50 Hz, based on the chip's nominal 25 MHz oscillator. Confirm servo compatibility and actual pulse width with a scope before connection. The software's 500–2500 us absolute envelope is not a safe range for any particular servo.
- Verify bus/address with board docs and a safe disconnected bench setup; the CLI defaults (bus 1, address 0x40) are placeholders.

## Calibration workflow
1. Disconnect tendons/linkages and support the robot. Verify the physical stop and power supply, then establish a safe neutral using a separate servo tester or supervised bench instrumentation. The app does not implement an automatic sweep.
2. Determine narrow safe pulse endpoints and direction for each mechanism with its datasheet and bench tests. Never assume 0–180 degrees or the example values are safe. Confirm jaw clearance and pinch points.
3. `cp config/hardware.example.json config/hardware.local.json`. Remove joints that are not present (keep `jaw`), assign unique channels, set measured endpoints (`start_us`, `end_us`), normalized neutral and `calibrated: true` only after testing. Reversed endpoints invert movement. For jaw, neutral should be the closed safe position and normalized 1 should be the opening direction.
4. Review gesture targets against the actual mechanism; presets assume head/eyes/arm neutral 0.5. If your neutral differs, adapt `aura/gestures.py` before use. Keep mechanical loads supported and operate only in a guarded workspace. The initial setpoint assumes the joint was placed at neutral, not measured.
5. After calibration, verify a single jaw-only configuration with `python3 -m aura --config config/hardware.local.json --hardware --audible say 'Hello'` and the actual I2C bus options if required. Confirm ARM only if all conditions are met. A Ctrl-C/SIGTERM attempts PWM release; use the physical cutoff immediately if anything moves incorrectly. Releasing PWM is not the same as cutting power; some servos hold position or behave unpredictably.
6. Only then test individual local gestures with the relevant joints. No walking, balance, collision detection, torque feedback or autonomous gesture execution is provided.

## Troubleshooting
- I2C permission errors: use appropriate distro device-group/udev rules; do not run the full app as root.
- Brownouts: disconnect servo power, review supply sizing, wiring and ground topology.
- Jaw lag: ALSA start latency and mechanics are not measured; current synchronization is approximate. Measure with a test recording before changing motion parameters.
- Gemini errors: see [Gemini API docs](https://ai.google.dev/gemini-api/docs); select a model your key can access and that supports `generateContent` and audio input if needed.
