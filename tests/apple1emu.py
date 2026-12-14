#!/usr/bin/env python3
"""Minimal Apple-1 emulator for testing cc65 programs.

It runs the real Woz Monitor ROM on the py65 6502 core, with RAM from $0000
(4K by default) and optionally 4K at $E000, the 6820 PIA for the keyboard and the display, and a
40 x 24 terminal. Like the real terminal, it shows only the 64 characters of
the 2513 character generator ($20-$5F), acts only on CR, and ignores all other
control codes. Lower case letters, which the real display can't show either,
appear as '~' so that a missing case conversion is easy to spot.
"""
import argparse, collections, os, sys
from py65.devices.mpu6502 import MPU

HERE = os.path.dirname(os.path.abspath(__file__))
WOZ_ROM = os.environ.get('WOZ_ROM', os.path.join(HERE, 'woz.rom'))

KBD, KBDCR, DSP, DSPCR = 0xD010, 0xD011, 0xD012, 0xD013


class Apple1Memory:
    def __init__(self, ramtop, terminal, keys, e000_bank=False):
        self.m = bytearray(0x10000)
        self.ramtop = ramtop
        self.e000_bank = e000_bank
        self.terminal = terminal
        self.keys = keys
        self.dspcr = 0
        rom = open(WOZ_ROM, 'rb').read()
        assert len(rom) == 256, 'the Woz Monitor ROM must be 256 bytes'
        self.m[0xFF00:0x10000] = rom

    def __len__(self):
        return 0x10000

    def __getitem__(self, a):
        if isinstance(a, slice):
            return [self[i] for i in range(*a.indices(0x10000))]
        if a < self.ramtop or a >= 0xFF00 or (self.e000_bank and 0xE000 <= a < 0xF000):
            return self.m[a]
        if a == KBDCR:
            return 0x80 if self.keys else 0x00
        if a == KBD:
            return (self.keys.popleft() | 0x80) if self.keys else 0x80
        if a == DSP:
            return 0x00          # display always ready
        if a == DSPCR:
            return self.dspcr
        return 0x00

    def __setitem__(self, a, v):
        if isinstance(a, slice):
            for i, x in zip(range(*a.indices(0x10000)), v):
                self[i] = x
            return
        v &= 0xFF
        if a < self.ramtop or (self.e000_bank and 0xE000 <= a < 0xF000):
            self.m[a] = v
        elif a == DSPCR:
            self.dspcr = v
        elif a == DSP and self.dspcr & 0x04:   # data register, not DDR
            self.terminal.put(v & 0x7F)


class Terminal:
    def __init__(self):
        self.lines = ['']
        self.raw = []

    def put(self, c):
        self.raw.append(c)
        if c == 0x0D:
            self.newline()
            return
        if c < 0x20:
            return                                  # not shown by the real terminal
        ch = chr(c) if c < 0x60 else '~'            # 2513 has no lower case
        if len(self.lines[-1]) == 40:
            self.newline()
        self.lines[-1] += ch

    def newline(self):
        self.lines.append('')
        if len(self.lines) > 24:
            self.lines.pop(0)

    def text(self):
        return '\n'.join(self.lines).rstrip('\n')


class Apple1:
    def __init__(self, ramtop=0x1000, e000_bank=False):
        self.terminal = Terminal()
        self.keys = collections.deque()
        self.mem = Apple1Memory(ramtop, self.terminal, self.keys, e000_bank)
        self.cpu = MPU(memory=self.mem)
        self.cpu.pc = 0xFF00

    def run(self, cycles):
        c = self.cpu
        end = c.processorCycles + cycles
        while c.processorCycles < end:
            c.step()

    def type(self, text):
        for ch in text:
            self.keys.append(0x0D if ch == '\n' else ord(ch))

    def run_until_idle(self, max_cycles=50_000_000):
        """Run until all typed keys are consumed and the program waits again."""
        c = self.cpu
        end = c.processorCycles + max_cycles
        while c.processorCycles < end:
            self.run(20_000)
            if not self.keys:
                self.run(200_000)
                return

    def load(self, data, addr):
        for i, b in enumerate(data):
            self.mem[addr + i] = b


def woz_hex(data, addr):
    """The program as Woz Monitor input: lines of 'ADDR: XX XX ...'."""
    lines = []
    for offset in range(0, len(data), 8):
        chunk = data[offset:offset + 8]
        lines.append('%04X: %s' % (addr + offset, ' '.join('%02X' % b for b in chunk)))
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('bin', nargs='?')
    ap.add_argument('--addr', type=lambda x: int(x, 0), default=0x0280)
    ap.add_argument('--ram', type=lambda x: int(x, 0), default=0x1000)
    ap.add_argument('--keys', default='', help='typed after the program starts (\\n = RETURN)')
    ap.add_argument('--paste', action='store_true', help='load by typing hex into the monitor')
    a = ap.parse_args()
    apple = Apple1(a.ram)
    apple.run(100_000)
    if a.bin:
        data = open(a.bin, 'rb').read()
        if a.paste:
            apple.type(woz_hex(data, a.addr))
            apple.run_until_idle(2_000_000_000)
        else:
            apple.load(data, a.addr)
        apple.type('%XR\n' % a.addr)
        apple.run_until_idle()
        if a.keys:
            apple.type(a.keys.encode().decode('unicode_escape'))
            apple.run_until_idle()
    print(apple.terminal.text())
    print('-- PC=%04X' % apple.cpu.pc)
