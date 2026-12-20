# Caught Red-Handed: The Guilty Cat

[![make.fun · u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/cryptocollectorid/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/leaderboard)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/cryptocollectorid/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

An orange tabby sits bolt upright beside a freshly toppled coffee mug,
pupils sliding sideways, one coffee-stained paw raised in the universal
"who, me?" gesture — while a trail of coffee paw prints leads straight
from the puddle back to the cat. Caption: **I WAS FRAMED.**

`main.py` draws the whole scene procedurally (shapes, gradients, shading,
bitmap type) using only the Python standard library — it ships its own PNG
encoder (`zlib` + `struct`), renders at 2x and box-downscales for
anti-aliasing, and writes a single 1000x1000 PNG.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (creating `/output` if needed). For local
testing, set `ENTRY_OUTPUT=/path/to/entry.png` to write elsewhere; if
`/output` is not writable it falls back to `./output/entry.png`.

## License

MIT — see [LICENSE](LICENSE).
