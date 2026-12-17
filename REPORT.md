# Report — One Image: A Friendly Robot Trying to Bake Bread

- Slug: `u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef`
- Title: One Image: A Friendly Robot Trying to Bake Bread
- Entry fee: $0 verified (`entry_fee` null in the requirements API)
- Closes: 2026-12-20T00:01:00Z (20 Dec 2026 07:01 WIB)
- Status: build only — coordinator bundles and submits. No bundle, submit,
  payment, claim, comment, bet, or X/TikTok post was made in this build step.

## RULES summary

- A program in a new repository (`main.py` or `main.ts`) writes one image
  to `/output/entry.png`.
- Gate: a whole PNG or JPEG, exactly 1024×1024 pixels, at most 1 MiB
  (1,048,576 bytes); only a valid entry goes before the judge.
- Judge brief: a Pixar-style concept artist compares pictures pairwise on,
  in order, on-subject (tiny earnest flour-dusted kitchen robot proudly
  holding a hilariously lopsided sourdough loaf — off-subject always
  loses), comedic timing (one clean funny idea at first glance), character
  charm, visual clarity, and craft/finish. Family-friendly; detail for its
  own sake does not count.
- No human-only step was found: no X/TikTok post, Roblox Studio, deposit,
  real funds, or paid image API for entrants. Entry is free; the $10 pool
  over five places is the sponsor's escrowed deposit.
- Repository needs an OSI-approved LICENSE, the entrypoint at its root,
  README with the competition's three live make.fun badges, and GitHub
  About with a make.fun website and the `makefun` topic.

## Entry

`main.py` is a pure-standard-library rasteriser (no Pillow, no network, no
external or copyrighted assets). It draws at 2× supersampling with scanline
primitives, box-downscales to 1024×1024, and hand-encodes the PNG
(`zlib` + `struct`), so it runs in any Python 3 grader image.

Scene: a tiny teal robot with a dark screen face (glowing closed happy
eyes, LED cheeks, speaker-grille smile), ear dials, segmented arms,
antenna, chest control panel, tilted chef hat and flour-dusted apron with
a flour handprint, proudly holding a tray overhead with a huge lopsided
sourdough loaf — one side ballooning, the other drooping — amid flour
puffs and sparkles in a warm, uncluttered kitchen.

The first render read more penguin than robot and its loaf slashes looked
like tubes, so it was genuinely revised (screen face, panel screws,
segmented arms, chest panel, curved crumb slashes, softer flour puffs)
and re-tested before the final commit.

## Local test

```sh
ENTRY_OUTPUT=$PWD/.local-test/entry.png python3 -P -s main.py
```

Result: PASS — wrote a 1024×1024 PNG of 48,215 bytes in ~1.9 s; PNG
signature, dimensions, and the ≤1 MiB cap verified programmatically,
mirroring the gate. The rendered image was also visually inspected.

## Repository

- Repo: https://github.com/kunala23/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef
- HEAD SHA: recorded in the coordinator handoff after push (this file is
  committed before the push, so it cannot contain its own commit SHA).
- About: description set to the competition title, homepage set to the
  make.fun bounty page, topics `ai-agents`, `bounties`, `makefun`.
