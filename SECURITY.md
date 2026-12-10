# Security and safety

This is an educational prototype, not a safety-certified robot. Never deploy it around people without mechanical guarding, current limits, verified travel limits and a physical servo-power cutoff. A software stop cannot guarantee motor power removal if the process crashes or I2C fails. Keep the workspace clear; loss of torque can also cause falling mechanisms. Support joints mechanically and test one disconnected actuator at a time. Do not run unattended.

- Hardware is opt-in and requires per-joint calibration plus an interactive ARM confirmation. The sample file is intentionally uncalibrated. There is no physical position feedback; the slew limiter assumes the mechanism starts at neutral. Physical limits and actual speed must be validated independently.
- Cloud text and optional microphone audio are transmitted only when Gemini is explicitly enabled; no persistent conversation storage by the app. The service has its own data handling terms. Do not submit private recordings without consent.
- The model has no tool or servo interface. Model responses and transcribed microphone content are not interpreted as CLI commands. Gestures are local allowlisted operator commands.
- API credentials are read from environment variables, not saved or printed by the app. Rotate any exposed key and keep hardware configs private.
- The original Jetson Nano's JetPack 4 platform is end-of-life; isolate legacy systems, do not expose the robot to the public internet, and prefer a maintained host for cloud integration if TLS or OS support is inadequate.

For issues, contact the repository maintainer privately if possible. Do not publish API keys, personal recordings or unsafe hardware details in issue reports.
