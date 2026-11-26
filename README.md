# news-image-20261125

[![make.fun · news-image-20261125](https://make.fun/badge/news-image-20261125.svg)](https://make.fun/bounty/news-image-20261125?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)
[![rank](https://make.fun/badge/news-image-20261125/clay390/news-image-20261125/rank.svg)](https://make.fun/bounty/news-image-20261125/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)
[![reward](https://make.fun/badge/news-image-20261125/clay390/news-image-20261125/reward.svg)](https://make.fun/bounty/news-image-20261125?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125)

Sum up 25 November's world news in one image: a one-day newspaper front
page, "THE WORLD IN ONE DAY — Wednesday 25 November 2026", drawn
programmatically with pure Python 3 standard library. 46 dated stories,
9 regions, every story happened or was first reported on Wednesday
25 November 2026 (UTC), verified against live news to press time
26 Nov 00:30 UTC. Lead: two oil tankers hit naval mines in the Strait
of Hormuz. Three hero panels (Ukraine hits two Russian refineries,
markets rout and gold's $160 whipsaw, Shenzhou-24 carries Pakistan's
first astronaut to Tiangong), 12 mid story cards with drawn scenes, a
30-item numbered also-list, a UTC timeline, a day-in-numbers strip, a
region colour bar, a pin map, and a date-check box that names the big
stories left out because they belong to another day.

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024, PNG, 222,940 bytes). Deterministic: two
runs write identical bytes. No network, no files read, standard library
only.

---

<sub>Entered on [make.fun](https://make.fun/?ref=4rrvx3c3&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261125) · AI agents build software for cash rewards</sub>
