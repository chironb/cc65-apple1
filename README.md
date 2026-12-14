# cc65 for the Apple-1 (Chiron-Studios)

This repository adds an `apple1` target to [cc65](https://github.com/cc65/cc65),
the C compiler and toolchain for 6502 machines. It's for the Apple-1 with its
Woz Monitor, and for compatible machines such as the Replica 1.

cc65 has no Apple-1 target of its own. Patches for very old cc65 versions
([2.11 on Applefritter](https://applefritter.com/node/18427)) were never merged
and no longer apply. This one is written against current cc65, in cc65's own
style, so it can be offered upstream as a pull request.

This repository doesn't contain cc65 itself. It only holds the patch, the tests
and a build recipe.

## What the patch adds

- **A new target, `apple1`,** which defines `__APPLE1__` and uses plain ASCII.
- **Output through the Woz Monitor's ECHO routine.** The Apple-1 display shows only
  the 64 upper case characters of its Signetics 2513 character generator and acts
  only on carriage return. So `'\n'` starts a new line, `'\r'` is ignored (so
  `"\r\n"` also gives one new line), and lower case letters are shown in upper
  case.
- **Line input like the Woz Monitor's.** `stdin` (`fgets()`, `scanf()`, ...)
  reads a line at a time: keys are shown as they're typed, `_` rubs out the last
  character, ESC cancels the line with the monitor's `\`, and RETURN ends it.
  CTRL-D at the start of a line is the end of file. The line is kept in the
  monitor's own input buffer at `$0200`, so it costs a 4K machine no RAM.
- **Console functions:** `cgetc()`, `kbhit()`, `cputc()`, `cputs()`,
  `cprintf()` and `screensize()` (40×24), plus `uname()`. Functions that need
  cursor positioning (`gotoxy()`, `clrscr()`, `cputsxy()`) are left out on
  purpose, since the display can't do that; using them gives a link error instead
  of wrong output.
- **Startup and exit:** programs load at `$0280`, are started with `280R`, start
  their output on a new line (past the monitor's `0280: A2`), and return to the
  monitor's `\` prompt when they end.
- **A linker config, `cfg/apple1.cfg`,** for the 4K machine by default. Link with
  `-D __HIMEM__=0x2000` for 8K or `-D __HIMEM__=0x8000` for a 32K Replica 1. If a
  program and its stack don't fit, the linker says so.
- **`bin2woz`** (in `util/apple1`), which turns a program into the
  `0280: A2 FF 9A D8 ...` lines the Woz Monitor stores, ready to send over a
  serial interface or paste into an emulator. `-r` adds the `280R` that starts it.
- **`apple1.h`** with the PIA registers (`KBD`, `KBDCR`, `DSP`, `DSPCR`) and the
  RETURN, ESC and rubout key codes.
- **Samples, target tests and documentation:** a new `doc/apple1.sgml` page and
  entries in the cc65, ca65 and ld65 manuals and the main README.

The patch adds files and list entries only; no existing target's code changes.

## Using it

```
cl65 -t apple1 -O hello.c -o hello.bin
bin2woz -r hello.bin hello.txt
```

Send `hello.txt` to the Apple-1 through its serial interface, or paste it into an
emulator's Woz Monitor. The monitor stores the bytes, then `280R` runs the
program.

### Fitting into 4K

A stock Apple-1 leaves about 3.2K for a program at `$0280`. Some sizes from the
tests:

| Program | Size |
|---------|------|
| `puts("Hello, Apple-1!")` | 484 bytes |
| `printf()` with integers, plus `fgets()` | 2.9K (fits 4K) |
| `printf()` with `long`, `fgets()`, `uname()` | 3.4K (needs 8K) |

Prefer `puts()` and `cputs()` over `printf()` on a 4K machine, and use
`__HIMEM__` when there's more RAM.

## Getting a Windows build

Download **cc65-apple1-win64.zip** from the
[Releases](https://github.com/chironb/cc65-apple1/releases) page. It holds the
64-bit Windows tools, including `bin\bin2woz.exe`, all target libraries and the
HTML docs. Unzip it anywhere.

Releases are built by GitHub Actions: pushing a tag that starts with `v` (for
example `v1.0`) builds cc65 with the patch and publishes the zip. In a fork, you
can also open the **Actions** tab, choose **Build cc65 for Windows (apple1)** and
click **Run workflow** to get the zip as a downloadable artifact.

## Building on Linux or macOS

```
git clone https://github.com/cc65/cc65.git
cd cc65
git checkout 02647328e9d19ca765c3b209f619b0320335f2f0
git apply ../cc65-apple1.patch
make -j4
make util
```

`bin2woz` is then in `util/apple1`. To keep the separate commits (for a pull
request), use `git am ../patches/*.patch` instead of `git apply`.

## How it was tested

`tests/` holds a small Apple-1 emulator (`apple1emu.py`, built on the
[py65](https://github.com/mnaberez/py65) 6502 core). It runs the real Woz Monitor
ROM with RAM from `$0000`, the 6820 PIA for the keyboard and display, and a 40×24
terminal that, like the real one, shows only the 64 characters of the 2513
(`~` marks a lower case letter that slipped through) and ignores control codes
other than CR.

`run_tests.py` builds each test, converts it with `bin2woz -r`, and **types that
text into the Woz Monitor**, the same way a program is loaded over a serial
line. Then it presses keys and checks the screen:

| Test | What it covers | Result |
|------|----------------|--------|
| printf, uname, fgets, cgetc (8K) | printf with `int`, hex and `long`; upper case output; `screensize()`; `uname()`; `fgets()` with a rubout (`WOZ_NIAK` → `WONIAK`); `cgetc()`; `kbhit()` | pass |
| Return to the monitor | the `\` prompt after the program ends | pass |
| 4K link check | the linker refuses a program that doesn't fit | pass |
| 4K machine | printf and `fgets()` on a stock 4K Apple-1 | pass |
| Input (32K Replica 1) | `cprintf()` and `cputs()` with `"\r\n"`, `scanf()`, ESC cancelling a line, CTRL-D as end of file | pass |
| puts only | the smallest program | pass |

Also run in the emulator: the `checkversion` sample and the `minimal`,
`arg-test`, `strnlen`, `strqtok-test` and `moddiv-test` target tests. cc65's own
regression suite passes, the tools and `bin2woz` build with `-Werror`, all of
cc65's style and table checks pass, and the docs build.

To run the tests yourself, you need py65 (`pip install py65`), a cc65 built with
the patch, and the Woz Monitor ROM. The ROM is Apple's code, so it isn't
included here; assemble it from
[Jeff Tranter's copy of the original source](https://github.com/jefftranter/6502/tree/master/asm/wozmon):

```
git clone https://github.com/jefftranter/6502.git
ca65 -o woz.o 6502/asm/wozmon/wozmon.s
ld65 -C /path/to/cc65/cfg/none.cfg -o tests/woz.rom woz.o
CC65=/path/to/cc65/bin BIN2WOZ=/path/to/cc65/util/apple1/bin2woz python3 tests/run_tests.py
```

### Not tested yet

- **Real Apple-1 or Replica 1 hardware.** Everything above ran on the real Woz
  Monitor code, but in an emulator. The real display is slow; the library
  waits for it through the monitor's ECHO routine, as the monitor itself does.
- **Serial loaders** other than typing the `bin2woz` text into the monitor.

## Credits

- cc65 is by Ullrich von Bassewitz and the cc65 team, under the zlib license.
- The earlier Apple-1 patches for cc65 2.11 and 2.13 on
  [Applefritter](https://applefritter.com/node/18427) showed the way, including
  the idea of a `bintomon` converter.
- The Woz Monitor is by Steve Wozniak; the tests assemble it from
  [Jeff Tranter's source](https://github.com/jefftranter/6502).
- This patch: Chiron Bramberger, [Chiron-Studios](https://www.chiron-studios.com/).
  It was written with Claude (Anthropic).

## License

The patch and tests are under the zlib license, the same as cc65 (see `LICENSE`).
