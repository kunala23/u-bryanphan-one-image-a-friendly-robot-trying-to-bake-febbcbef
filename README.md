# One Image: A Friendly Robot Trying to Bake Bread

[![make.fun competition](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/kunala23/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/rank.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/kunala23/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/reward.svg)](https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

A tiny, earnest kitchen robot — chef hat askew, dusted in flour, flour
handprint on its apron — proudly holds a hilariously lopsided sourdough
loaf overhead: one side balloons up, the other droops. One clean comic
idea in a warm, uncluttered kitchen, readable at a glance.

## How it works

`main.py` is a pure-standard-library rasteriser (no Pillow, no network, no
external assets). It draws the scene with scanline primitives at 2×
supersampling, box-downscales to 1024×1024 for anti-aliased edges, encodes
the PNG by hand with `zlib` + `struct`, validates the gate shape
(1024×1024, at most 1 MiB), and writes `/output/entry.png`.

Run it the way the grader does:

```sh
python3 -P -s main.py
```

For a local check, redirect the output:

```sh
ENTRY_OUTPUT=/tmp/entry.png python3 -P -s main.py
```

Competition: https://make.fun/c/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef
