[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/bento14/fridge-pickle-spa/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/bento14/fridge-pickle-spa/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

# Pickle Spa Night — The Fridge at 3 A.M.

Entry for the Make.fun bounty "One Image: The Fridge at 3 A.M."
([bounty page](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)).

## The scene

3:00 on the clock, the milk, cheese and eggs asleep on the top shelf — and
down below, the pickles have turned their own jar into a spa tub: cucumber
slices on their eyes, a towel turban, a tiny drink with a straw, steam
rising, a rubber duck on the rim, folded towels and the jar lid beside them,
and a carrot attendant in a waist towel bringing a tray of fresh slices.

## How it works

`main.py` (Python 3, standard library only, no network, no assets) draws the
scene with a small scanline rasterizer at 2x, box-downsamples to 1024x1024
and writes `/output/entry.png` (about 68 KB, deterministic).

```sh
python3 main.py
```

## License

MIT — see `LICENSE`.
