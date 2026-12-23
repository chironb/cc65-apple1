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

- **A new target, `apple1`,** which defines `__APPLE1__` and uses ASCII, with
  `'\n'` and `'\r'` swapped as on the Commodore targets. The Apple-1 display
  starts a new line on a carriage return (CR), so `"...\n"` strings are stored
  with CR at the end, the way the hardware wants them.
- **Output through the Woz Monitor's ECHO routine.** The Apple-1 display shows only
  the 64 upper case characters of its Signetics 2513 character generator and acts
  only on carriage return. So `'\n'` (CR) starts a new line, `'\r'` is ignored (so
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
- **A linker config for each usual RAM layout** (see the table below). If a
  program and its stack don't fit, the linker says so.
- **`bin2woz`** (in `util/apple1`), which turns a program into the
  `0280: A2 FF 9A D8 ...` lines the Woz Monitor stores, ready to send over a
  serial interface or paste into an emulator. It takes several files, each with
  its own load address (`game.bin.e000@E000`). `-r` adds the `280R` that starts
  the program.
- **`apple1_upper_charmap.h`** (and `apple1_upper_charmap.inc` for assembly), an
  opt-in header that stores a program's strings and character constants in
  upper case, as the Apple-1's display and keyboard use them. See below.
- **`apple1.h`** with the PIA registers (`KBD`, `KBDCR`, `DSP`, `DSPCR`) and the
  RETURN, ESC and rubout key codes.
- **Samples, target tests and documentation:** a new `doc/apple1.sgml` page and
  entries in the cc65, ca65 and ld65 manuals and the main README.

The patch adds files and list entries only; no existing target's code changes.

## Using it

```
cl65 -t apple1 -O hello.c -o hello.bin
bin2woz -r -o hello.txt hello.bin
```

Send `hello.txt` to the Apple-1 through its serial interface, or paste it into an
emulator's Woz Monitor. The monitor stores the bytes, then `280R` runs the
program.

### Memory configurations

Pick the one that matches the machine's RAM with `-C`:

| Config | RAM | C stack | Notes |
|--------|-----|---------|-------|
| `apple1.cfg` (default) | 4K at `$0000` | 128 bytes | the Apple-1 as sold |
| `apple1-8k.cfg` | 8K at `$0000` | 128 bytes | |
| `apple1-8k-e000.cfg` | 4K at `$0000` + 4K at `$E000` | 128 bytes | the other layout Apple sold; code goes in the `$E000` bank |
| `apple1-32k.cfg` | 32K at `$0000` | 1K | Replica 1 |

The 4K + 4K layout writes two files: the one you name with `-o`, for `$0280`,
and the same name with `.e000` added, for `$E000`. Give both to `bin2woz`:

```
cl65 -t apple1 -C apple1-8k-e000.cfg -O game.c -o game.bin
bin2woz -r -o game.txt game.bin game.bin.e000@E000
```

Both 8K layouts have the same room for a program, so one that fits either
fits the other. The stack size can be changed with `-D __STACKSIZE__=0x100`,
and in the single-bank configs the top of RAM with `-D __HIMEM__=0x6000`.

### Upper case text and older Apple-1 programs

By default lower case stays lower case in memory, because the C library needs
it (`printf()` tells `%x` from `%X`), and the console functions show it in
upper case. Programs written for the older Apple-1 cc65 hacks often print
through the monitor's ECHO routine themselves, or compare keys from the
keyboard (which sends only upper case) with lower case constants like `'y'`.
For those, add one line after the other includes:

```c
#include <apple1_upper_charmap.h>
```

Then every string and character constant in that file is stored in upper case.
The catch: the letters in `printf()` and `scanf()` format strings change too
(`%d` becomes `%D`), so use it only in files that don't pass format strings to
the library.

The 128-byte stack default was measured, not guessed: a full text adventure
written for an older Apple-1 cc65 hack built with this one added line, played
through on all four configs, and never used more than 96 bytes of C stack.

### Fitting into 4K

A stock Apple-1 leaves about 3.2K for a program at `$0280`. Some sizes from the
tests:

| Program | Size |
|---------|------|
| `puts("Hello, Apple-1!")` | 484 bytes |
| `printf()` with integers, plus `fgets()` | 2.9K (fits 4K) |
| `printf()` with `long`, `fgets()`, `uname()` | 3.4K (needs 8K) |

Prefer `puts()` and `cputs()` over `printf()` on a 4K machine, and use a
bigger config when there's more RAM.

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
ROM with RAM from `$0000` (and optionally at `$E000`), the 6820 PIA for the keyboard and display, and a 40×24
terminal that, like the real one, shows only the 64 characters of the 2513
(`~` marks a lower case letter that slipped through) and ignores control codes
other than CR.

`run_tests.py` builds each test, converts it with `bin2woz -r`, and **types that
text into the Woz Monitor**, the same way a program is loaded over a serial
line. Then it presses keys and checks the screen:

| Test | What it covers | Result |
|------|----------------|--------|
| printf, uname, fgets, cgetc (`apple1-8k.cfg`) | printf with `int`, hex and `long`; upper case output; `screensize()`; `uname()`; `fgets()` with a rubout (`WOZ_NIAK` → `WONIAK`); `cgetc()`; `kbhit()` | pass |
| Return to the monitor | the `\` prompt after the program ends | pass |
| 4K + 4K (`apple1-8k-e000.cfg`) | the same program split across `$0280` and `$E000`, loaded as two files | pass |
| 4K link check | the linker refuses a program that doesn't fit | pass |
| 4K machine (`apple1.cfg`) | printf and `fgets()` on a stock 4K Apple-1 | pass |
| Input (`apple1-32k.cfg`, Replica 1) | `cprintf()` and `cputs()` with `"\r\n"`, `scanf()`, ESC cancelling a line, CTRL-D as end of file | pass |
| Upper case charmap | `apple1_upper_charmap.h`: a string written straight to the display PIA comes out right; `key == 'y'` matches the Y key | pass |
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

## Machine Tools Disclosure

<table>
<tr>
<td width="240" valign="top"><a href="https://github.com/chironb/Machine-Generated-Disclosure-Logos"><img src="https://raw.githubusercontent.com/chironb/Machine-Generated-Disclosure-Logos/main/Machine_Logos_Level3_Machine_Assisted_150DPI.png" width="220" alt="HUMAN CRAFTED logo"></a></td>
<td valign="top">

**MACHINE ASSISTED**

A balance between machine-generated and intentional human-created content.

I created a working version of the cc65 patched Apple-1 compiler based off of the patch posted to the [AppleFritter website](https://www.applefritter.com/node/18427) and used it myself to compile a yet unreleased game for the Apple-1. However, I am not a compiler expert, and although my version did compile it did not work with functions like printf. I additionally added configurations so that a program could be compiled and run within fragmented memory - for example where the Apple-1 had 4KB of RAM at $0000 and then another 4KB RAM at $E000 which was a common configuration. 

Recently I used Claude to take the patch, and my work, and put together a proper patch for cc65 that fully supports compiling for the Apple-1 as you would any other valid cc65 target. Therefore this work is about half the original AppleFritter patch and my work, and about half AI generated content. That's a rough estimate and I'm trying not to over represent the human involvement. I think this is accurate since the starting point for the AI was a functional compiler that didn't support all the compiler features correctly. If the starting point was simply the prompt and no code and work that humans created then I would have rating this as being "MACHINE ASSEMBLED" instead. I think this 50%/50% assessment is an overly cautious but fair evaluation. 

*[What does this logo mean?](https://github.com/chironb/Machine-Generated-Disclosure-Logos)*

</td>
</tr>
</table>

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
