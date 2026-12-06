[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/bookingcoconut168/news-in-one-image/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202/bookingcoconut168/news-in-one-image/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202)

# Today's News in One Image — Monday 7 December 2026

Entry for the [make.fun bounty "Today's News in One Image: sum up Monday 7 December 2026 in a single page"](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-55c7c202).

`main.py` (pure Python standard library, no network, deterministic) draws a
1024×1024 newspaper front page — "THE MONDAY GLOBE" — and writes it to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).

The page leads with Thailand's airstrikes on Cambodia after the border
ceasefire collapsed, followed by six story cards (Trump doubting the
Netflix–Warner Bros deal, the Pakistan mine attack, Lula's surgery and
Bolsonaro's house arrest, Le Pen meeting Meloni, Sri Lanka's scam
crackdown, the EU's migrant "return hubs") and a 16-item wire digest —
23 real stories in total, every one sourced and dated Monday 7 December
2026 (one Gaza item is labelled as announced 6 Dec).

Text is drawn from bitmap glyphs in `fontdata.py` (rendered at build time
from DejaVu TTFs); scenes are drawn with the small vector rasteriser in
`main.py`. No third-party packages are needed at grade time.

## Run

```sh
python3 main.py
```

## Validate

```sh
python3 -c "import struct; d=open('entry.png','rb').read(); print(d[:8]==b'\x89PNG\r\n\x1a\n', struct.unpack('>II', d[16:24]), len(d))"
# True (1024, 1024) < 1048576
```
