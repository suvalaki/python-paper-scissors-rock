# Partition recipes

D4 implements chronological cold-start action consumption and complete equal-sized
segments. These recipes also describe later context/feature-fitting extensions.
See [dataset training](../../../docs/datasets-architecture.md).

**Generated segments:** materialize independent complete segments using a declared,
versioned seed derivation and disjoint named train, validation and test seed sets.
Require the caller to supply those sets and segment extents; record them in a
partition manifest alongside the source digest. Never split a single decision or
let a history window cross a segment/reset boundary. Start each evaluation segment
with empty policy context.

**Stock-derived actions:** partition immutable source chronology before fitting
thresholds or features. Supply disjoint completed-session intervals, exchange
calendar identity and an explicit preceding-session requirement. N mapped actions
require N+1 usable closes; additional H prior actions require N+H+1 closes.
Fit thresholds on training only and freeze them for validation/test. Preserve the
source availability timestamps; future prices cannot enter earlier observations.
Choose any supervised purge/embargo from the actual feature and target spans,
rather than assuming H is sufficient.

**Consumption:** a one-sided series can supply an opponent to a sole live driver.
It is not a complete learning sample. The existing collector retains environment
advancement and policy-owned updates; unsupported offline replay remains rejected.
Cutoffs retain their genuine final observation and bootstrap classification.
