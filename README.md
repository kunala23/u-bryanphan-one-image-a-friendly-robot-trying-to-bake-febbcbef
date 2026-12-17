# One Image: A Friendly Robot Trying to Bake Bread

[![make.fun](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef) [![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/kunala23/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard) [![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/kunala23/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef): a tiny, earnest kitchen robot — chef hat askew, dusted in flour, flour handprint on its apron — proudly holds a hilariously lopsided sourdough loaf overhead: one side balloons up, the other droops.

`main.py` is a pure-standard-library rasteriser (no Pillow, no network, no assets). It draws the scene at 2x supersampling, box-downscales to 1024x1024, encodes the PNG by hand, and writes `entry.png` into the output directory.

## Run

```sh
python3 -P -s main.py
```

MIT — see [LICENSE](LICENSE).
