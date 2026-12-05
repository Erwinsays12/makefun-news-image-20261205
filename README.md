# The World in One Day — Saturday 5 December 2026

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/c/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/Erwinsays12/makefun-news-image-20261205/rank.svg)](https://make.fun/c/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/Erwinsays12/makefun-news-image-20261205/reward.svg)](https://make.fun/c/news-image-20261205)

Entry for the [make.fun competition "Sum up 5 December's world news in one
image"](https://make.fun/c/news-image-20261205).

`main.py` is a pure-stdlib Python program that draws a newspaper front page
for Saturday 5 December 2026 and writes it to `entry.png` (1024x1024, under
1 MiB). It draws everything itself — masthead, headlines, pictograms and a
hand-built 5x7 bitmap font — with no network, no clock and no randomness, so
two runs write byte-identical files.

The page sums up the day's news as first reported on 5 December 2026:

- **Lebanon** — grenade blast wounds soldiers amid Hezbollah protests
- **Markets** — Bitcoin slides below $50,000 on encryption-security fears
- **Chess** — Gukesh vs Sindarov, Game 9 drawn; Sindarov keeps the lead
- **United States** — ex-Trump adviser John Bolton jailed over classified
  files; Supreme Court refuses to halt the Fort Hood execution
- **Asia** — Kim Jong Un ends his state visit to China
- **Also today** — UN seeks $2.8bn for the Horn of Africa, rains flood Gaza
  camps, India passes women's reservation bills, World Soil Day

Run it:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
