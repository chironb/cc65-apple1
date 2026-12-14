#!/usr/bin/env python3
"""Build the apple1 test programs with cc65, load each one into an emulated
Apple-1 by typing its bin2woz output into the real Woz Monitor, run it, and
check what the terminal shows.

    CC65=/path/to/cc65/bin BIN2WOZ=/path/to/bin2woz python3 run_tests.py
"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from apple1emu import Apple1

CL65 = os.path.join(os.environ.get('CC65', ''), 'cl65')
BIN2WOZ = os.environ.get('BIN2WOZ', 'bin2woz')
WORK = tempfile.mkdtemp(prefix='apple1-tests-')
failures = 0


def build(source, *flags, expect_overflow=False):
    config_name = flags[flags.index('-C') + 1].replace('.cfg', '') if '-C' in flags else 'apple1'
    output = os.path.join(WORK, os.path.splitext(os.path.basename(source))[0] + '-' + config_name + '.bin')
    result = subprocess.run([CL65, '-t', 'apple1', '-O', *flags, os.path.join(HERE, source),
                             '-o', output], capture_output=True, text=True)
    if expect_overflow:
        return result.returncode != 0 and 'overflow' in result.stderr
    if result.returncode != 0:
        sys.exit('build failed for %s:\n%s' % (source, result.stderr))
    return output


def run(binary, ram=0x1000, keys=(), e000_bank=False):
    apple = Apple1(ram, e000_bank)
    apple.run(100_000)
    files = [binary] + ([binary + '.e000@E000'] if e000_bank else [])
    woz_text = subprocess.run([BIN2WOZ, '-r'] + files, capture_output=True,
                              text=True, check=True).stdout
    apple.type(woz_text)                       # load and start, as over a serial line
    apple.run_until_idle(2_000_000_000)
    for chunk in keys:
        apple.type(chunk)
        apple.run_until_idle()
    return apple.terminal.text()


def check(name, screen, *expected, absent=()):
    global failures
    missing = [text for text in expected if text not in screen]
    present = [text for text in absent if text in screen]
    if missing or present:
        failures += 1
        print('FAIL %s: missing %r, unexpected %r\n%s\n' % (name, missing, present, screen))
    else:
        print('ok   %s' % name)


screen = run(build('hello.c', '-C', 'apple1-8k.cfg'), ram=0x2000,
             keys=['WOZ_NIAK\n', 'X'])
check('printf, upper case, uname, fgets with rubout, cgetc (apple1-8k.cfg)', screen,
      'HELLO FROM CC65 ON THE APPLE-1!', 'NUMBERS: -42 65535 0XBEEF 123456789',
      'SCREEN 40X24, MACHINE APPLE-1', 'NICE TO MEET YOU, WONIAK (6 CHARS).',
      "GOT 'X', KBHIT=0", absent=['~'])
check('returns to the monitor prompt', screen.rstrip().splitlines()[-1], '\\')

screen = run(build('hello.c', '-C', 'apple1-8k-e000.cfg'), e000_bank=True,
             keys=['WOZ_NIAK\n', 'X'])
check('4K + 4K at $E000, loaded as two files (apple1-8k-e000.cfg)', screen,
      'HELLO FROM CC65 ON THE APPLE-1!', 'NICE TO MEET YOU, WONIAK (6 CHARS).',
      "GOT 'X', KBHIT=0", absent=['~'])

check('4K link refuses a program that does not fit',
      'refused' if build('hello.c', expect_overflow=True) else '', 'refused')

screen = run(build('small4k.c'), keys=['HELLO WORLD\n'])
check('4K machine (apple1.cfg)', screen, 'LINE 3 OF A 4K PROGRAM', 'YOU TYPED: HELLO WORLD')

screen = run(build('inputtest.c', '-C', 'apple1-32k.cfg'), ram=0x8000,
             keys=['12 30\n', 'FIRST\n', 'JUNK\x1b', 'SECOND\n', '\x04'])
check('conio, scanf, ESC, CTRL-D (apple1-32k.cfg, Replica 1)', screen,
      'CONIO: CPRINTF WITH CR LF\nCPUTS LINE\n', 'SUM = 42', '[FIRST]', 'JUNK\\',
      '[SECOND]', '2 LINES, THEN END OF FILE', absent=['[JUNK', '~'])

screen = run(build('charmaptest.c'), keys=['Y'])
check('apple1_upper_charmap.h: text straight to the display, key compare', screen,
      'STRAIGHT TO THE DISPLAY, IN UPPER CASE', "YES, 'Y' MATCHED THE Y KEY",
      absent=['~', 'NO MATCH'])

screen = run(build('tiny.c'))
check('puts only', screen, 'HELLO, APPLE-1!')

print('\n%s' % ('all tests passed' if not failures else '%d test(s) failed' % failures))
sys.exit(1 if failures else 0)
