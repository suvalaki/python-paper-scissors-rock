# Yahoo Finance prices

Independent `yahoo-finance-prices` / `yahoo_finance_prices` loader. It reuses
[yfinance](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html)
for daily prices and [exchange-calendars](https://github.com/gerrymanoim/exchange_calendars)
for holidays, early closes and DST. These dependencies belong only to this source.
The root `market-data` development group selects it for fixture tests;
the `datasets` group alone stays lighter.

`YahooFinanceSettings` requires a calendar and a nonnegative availability-delay
duration. Its builder composes client, calendar, clock and price source without
changing global library settings. Timeouts are finite positive real durations;
boolean timeouts and non-representable delays are rejected. Importing settings or
constructing a source makes no request. Only `load(PriceRequest)` downloads.

Requests supply exact session endpoints/counts, canonical Yahoo symbol/exchange/
currency, raw or adjusted basis and aware UTC as-of cutoff. Endpoints/count must
match the calendar before fetching. The history call explicitly disables automatic
adjustment, back adjustment, repair, rounding and pre/post market; it retains NaNs
for rejection. Raw selects Close, adjusted selects Adj Close. The exclusive end
is the day after the requested final session. No deprecated global error setting
is used.

The foreign boundary validates table shape, unique close columns, positive finite
numeric cells, aware daily labels and returned metadata. Labels normalize to
exchange-local midnight. Returned symbol, exchange, currency and timezone must
match the request/calendar. Missing symbols, aliases or case differences fail
instead of silently relabelling prices. Empty/error, malformed and incomplete
responses never publish partial snapshots. `YahooSourceError` retains causes.

Effective availability is the official close plus the chosen delay, recorded as
an assumption. Incomplete sessions and datetime overflow fail. Retrieval time,
library/calendar versions and retrospective qualification stay in the snapshot.
Revised/adjusted data is not certified as historical point-in-time information.
Tests inject clients and local DataFrames; calendar checks cover Thanksgiving,
its early close and DST. Imports/tests/quality checks make no live market requests.

No provider-local persistent history cache is added. Postgres/PyArrow/Hugging Face
storage strategies remain later work (#52).
