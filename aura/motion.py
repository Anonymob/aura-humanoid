"""Bounded normalized motion, simulation and optional PCA9685 output."""
import json
import math
import time


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def unit(value):
    if not finite(value) or not 0 <= value <= 1:
        raise ValueError('Joint position must be finite and between 0 and 1')
    return float(value)


class Joint:
    def __init__(self, spec):
        self.channel = spec['channel']
        self.start = spec['start_us']
        self.end = spec['end_us']
        self.neutral = unit(spec['neutral'])
        self.calibrated = spec.get('calibrated') is True
        if type(self.channel) is not int or not 0 <= self.channel < 16:
            raise ValueError('Invalid PCA9685 channel')
        if not all(finite(x) and 500 <= x <= 2500 for x in (self.start, self.end)) or self.start == self.end:
            raise ValueError('Invalid pulse endpoints (500–2500 us absolute envelope)')

    def pulse(self, position):
        return self.start + unit(position) * (self.end - self.start)


def load_joints(path):
    with open(path, encoding='utf-8') as stream:
        data = json.load(stream)
    joints = {name: Joint(spec) for name, spec in data['joints'].items()}
    if 'jaw' not in joints or len({j.channel for j in joints.values()}) != len(joints):
        raise ValueError('Jaw is required; channels must be unique')
    return joints


class Simulation:
    def __init__(self, verbose=False):
        self.positions = {}
        self.writes = 0
        self.released = False
        self.verbose = verbose

    def write(self, channel, pulse):
        self.positions[channel] = pulse
        self.writes += 1
        self.released = False
        if self.verbose:
            print('SIM channel {}: {:.1f} us'.format(channel, pulse))

    def release(self):
        self.positions.clear()
        self.released = True


class PCA9685:
    """Direct I2C driver for a dedicated 50 Hz PCA9685 board; no servo power control."""
    def __init__(self, bus=1, address=0x40):
        try:
            import smbus
        except ImportError:
            raise RuntimeError('Install python3-smbus on the hardware host')
        self.bus = smbus.SMBus(bus)
        self.address = address
        try:
            self.release()
            self.bus.write_byte_data(address, 0x00, 0x30)  # sleep + auto increment
            self.bus.write_byte_data(address, 0x01, 0x04)  # totem-pole output
            self.bus.write_byte_data(address, 0xFE, 121)  # nominal 25 MHz oscillator / 50 Hz
            self.bus.write_byte_data(address, 0x00, 0x20)
            time.sleep(0.005)
        except BaseException:
            try:
                self.release()
            finally:
                self.bus.close()
            raise

    def write(self, channel, pulse):
        ticks = int(round(pulse * 4096 / 20000.0))
        self.bus.write_i2c_block_data(self.address, 0x06 + 4 * channel,
                                      [0, 0, ticks & 255, (ticks >> 8) & 15])

    def release(self):
        failed = False
        for channel in range(16):
            try:
                self.bus.write_byte_data(self.address, 0x09 + 4 * channel, 16)
            except Exception:
                failed = True
        if failed:
            raise RuntimeError('Could not disable every PWM channel; cut servo power manually')

    def close(self):
        self.bus.close()


class Motion:
    def __init__(self, joints, backend, max_speed=0.7, clock=time.monotonic, sleep=time.sleep):
        if not finite(max_speed) or not 0 < max_speed <= 1:
            raise ValueError('Invalid normalized speed limit')
        self.joints, self.backend = joints, backend
        self.speed, self.clock, self.sleep = max_speed, clock, sleep
        self.positions = {name: j.neutral for name, j in joints.items()}
        self.last = {}
        self.stopped = False

    def set(self, name, position, max_speed=None):
        if self.stopped:
            raise RuntimeError('Motion disabled until restart')
        joint = self.joints[name]
        target = unit(position)
        now = self.clock()
        previous = self.positions[name]
        speed = self.speed if max_speed is None else min(self.speed, max_speed)
        # The first command assumes the mechanism was manually placed at neutral.
        dt = min(0.1, max(0.0, now - self.last.get(name, now - 0.02)))
        delta = max(-speed * dt, min(speed * dt, target - previous))
        value = previous + delta
        self.backend.write(joint.channel, joint.pulse(value))
        self.positions[name], self.last[name] = value, now
        return value

    def pose(self, targets, duration):
        if not finite(duration) or not 0 < duration <= 8:
            raise ValueError('Pose duration must be in (0, 8] seconds')
        for name, target in targets.items():
            if name not in self.joints:
                raise ValueError('Unknown joint: ' + name)
            unit(target)
        deadline = self.clock() + duration
        while self.clock() < deadline:
            for name, target in targets.items():
                self.set(name, target)
            self.sleep(min(0.02, max(0, deadline - self.clock())))

    def stop(self):
        self.stopped = True
        self.backend.release()
