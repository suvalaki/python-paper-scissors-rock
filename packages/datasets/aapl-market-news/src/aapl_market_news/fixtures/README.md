# Apple market and news sample

These two files let you compare policies on the same historical prices, first with price history alone and then with dated company news. The included snapshot runs offline.

## Price history

`aapl-prices.csv` contains all 506 observed daily bars in Plotly's example for Apple Inc. (Nasdaq ticker AAPL), from February 17, 2015 through February 16, 2017. The six columns preserve the source date, open, high, low, close and share volume. Prices are US dollars as reported in the source's OHLC columns. We omitted the separately adjusted close and the derived indicators. This is a historical snapshot from a chart example. It does not establish when later vendor corrections became available. [Source CSV](https://github.com/plotly/datasets/blob/master/finance-charts-apple.csv) · [Plotly license](LICENSE-plotly.txt)

To reproduce the extract, take the first six columns in source order and rename their headers to `date,open,high,low,close,volume`. The source Git blob ID is `7b1bab3953bb5cdf47e84de1048ca04b0c991987`. Use this identifier to check the input if the example file changes.

## Company announcements

`aapl-news.csv` contains 102 dated events from Apple's US Newsroom, including earnings announcements, product introductions, retail openings and developer updates. Each row has the US publication date, an original short factual description used as model input and the direct link to the issuer's article. Article text and images are excluded. The sample comes from historical archive listings and has gaps. A day with an empty news list means no item from **this sample** became available. This issuer-only feed cannot measure the impact of independent reporting or all market news. [Apple Newsroom archive](https://www.apple.com/newsroom/archive/)

## Timing

Apple's archive gives dates with day precision. An item first becomes usable at midnight in California **after** its published date. On trading days this is 03:00 Eastern, before the regular US equity session opens. Assign it once to the earliest observed bar at or after that instant. Friday and weekend bulletins therefore arrive together at the next trading session, including after a Monday holiday. This rule also covers early closes and avoids assuming a headline was known before a same-day decision.

For example, the March 9, 2015 Watch announcement first appears in the observation after the March 10 close. That observation can be used to predict the March 11 close-to-close move. Across the full sample, 69 sessions receive at least one announcement. The other 437 sessions carry an empty news list.
