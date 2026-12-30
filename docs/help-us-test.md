# Do You Own a Mindset? Help Us Test

[← Back to README](../README.md)

Everything on these pages comes from old manuals, from Mindset's own programs and from emulators. **None of our tests has run on a real Mindset yet.** If you have a working one, about half an hour with one floppy answers most of [what we still don't know](open-questions.md).

You need no knowledge of programming. The disk asks the questions and writes down the answers.

## What You Need

- A Mindset with a floppy drive that works
- One empty double-density floppy ("DD" or "360 KB")
- A way to write that floppy from today's computer: a 5.25" 360 KB drive with a board such as the [Greaseweazle](https://github.com/keirf/greaseweazle/wiki), or an old PC with such a drive

**You cannot write a floppy?** Perhaps a retro computer club near you can. You can help [without a disk](#without-a-disk), too.

## Five Steps

1. **Download [`test.img`](https://github.com/thePublicer/mindset_computer_doc/releases/download/test-disk-9/test.img).** This is the whole disk in one file.
2. **Write it to the floppy.** With a Greaseweazle:

   ```bash
   gw write --format=ibm.360 test.img
   ```

   Other ways, and what to do with a 1.2 MB drive: [Write a Floppy](floppy-preservation.md#5-write-a-floppy).
3. **Put it in drive A and switch the Mindset on.** It must not be write-protected. A menu appears by itself.
4. **Press these numbers, one after the other:**

   | Press | What happens | Time |
   | :--- | :--- | :--- |
   | `5` | You type one line: your model, and your monitor or TV | 1 minute |
   | `1` | Automatic tests. The screen flickers and may jump. Hold the space bar for two seconds when it asks you to | 4 minutes |
   | `2` | You look, listen and press keys, and say whether all was right | 5 minutes |
   | `3` | The same with a test picture, a tune and a small game | 5 minutes |
   | `6` | Only if you have a mouse: you move it as the screen tells you | 3 minutes |
   | `7` | The same: you hold down one key while you move the mouse | 1 minute |
   | `8` | Only on a Mindset II: you look at two pictures and answer four questions. **A photo of the first one helps a lot** | 2 minutes |
   | `4` | Things that no manual describes. **It can stop the machine**, so do it last. Then switch it off and on | 2 minutes |

   You can stop after any of them, and go on another day. Press `Esc` before you take the disk out.
5. **Send us `RESULT.TXT` from the floppy.** Read the floppy back in the same way that you wrote it (`gw read --format=ibm.360 back.img`). Then open a [GitHub issue](https://github.com/thePublicer/mindset_computer_doc/issues) and add the file. For that you need a free GitHub account.

Curious? The [Result Reader](https://thepublicer.github.io/mindset_computer_doc/tools/results.html) shows in your browser what your Mindset has said. It takes `back.img` as it is.

## Is It Safe?

- The disk writes only to itself, and only the file `RESULT.TXT`.
- One automatic test sets the clock for a moment and puts it back. If you switch off in the middle, the clock may be wrong afterwards. Another changes the position of the picture and the beeper switch, for much less than a second.
- Leave no other disk in the drives. The test does not write to them, but an old original is safer in its box.
- Choice `4` gives the chips orders that no program is known to give. We expect nothing worse than a machine that stops until you switch it off. Nobody can promise that, so leave it out if you prefer.
- If the machine has not run for years, read [Safety First](repair-guide.md#safety-first) in the Repair Guide before you switch it on.

The file says nothing about you except what you type into it. Issues on GitHub are public. Please add no ROM files and no commercial software.

## If the Menu Does Not Appear

That is a result, too. Tell us what you see, or send a photo. If you have a Mindset MS-DOS disk, start it, go to the drive with our disk, and type `test`.

## Without a Disk

Each of these helps:

- The version on the first screen, if it is **not** `1.07` or `V2.10`
- Photos of modules, cartridges and boards, with the numbers on the chips
- Disks and manuals that [we are missing](open-questions.md#from-a-drawer-or-an-attic)

## What Has Been Tested

The disk ran in the emulator Mindset_Rust on BIOS 1.07 and 2.10. The accuracy test, one of its programs, was started at many different moments there, to find tests that fail only now and then ([details](accuracy-test.md#what-has-been-tested)). The times in the table are estimates, except for `1`. Nobody has written the disk to a real floppy yet.

## See Also

- [Testing on a Real Mindset](real-mindset-testing.md): every step in detail, also for cartridges and a changed BIOS
- [What We Still Don't Know](open-questions.md)
- [Repair Guide](repair-guide.md)
