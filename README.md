# news-image-20261127

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/zurrrtzy-create/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/zurrrtzy-create/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

A newspaper front page summing up the world news of Friday 27 November
2026: 30 stories, from the Gulf widening — an Iranian drone attack on
Kuwait killing two Italian technicians and a Houthi strike on Aramco's
Jazan refinery killing a Nepali worker, Brent holding near $97 a barrel
— to a nor'easter swamping Thanksgiving on the US East Coast (900,000
without power, the 100th Macy's parade postponed for the first time ever)
and Trump saying Putin "certainly can" attend the Dec 14–15 G20 in
Florida while urging him to pull back aggression in Europe; plus China,
Japan and the EU hitting back at the US tariff plan, nine killed in Gaza
including a Hamas deputy minister, the EU summit ending in disarray,
China's stocks soaring (STAR 50 +12%), Nvidia on CreditWatch Negative,
a Bangkok refinery blast, China drilling a Taiwan landing, and 15 more
stories.

`main.py` (Python 3.13, standard library only) copies `entry.png` to
`/output/entry.png` (1024x1024, deterministic - two runs write identical
bytes). The image itself was rendered by `render.py` (Pillow + the real
EB Garamond and Playfair Display fonts in `fonts/`, SIL OFL). No network,
no randomness, no wall-clock time.

## Run it

```sh
python3 render.py   # re-renders entry.png from the story data in render.py
python3 main.py     # copies entry.png to /output/entry.png
```
