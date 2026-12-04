# Rock-paper-scissors seeded random actions

Scaffold for `rps-seeded-random-actions` / `rps_seeded_random_actions`.
Future `RpsSeededRandomActionsSettings` and `RpsSeededRandomActionsBuilder`
specialize `SeededRandomActionsBuilder[Gesture]` using the app's ordered catalogue.
Declare an explicit finite count, master seed and named stream/segment plan.
No source of global RNG state or automatic downloads belongs here.

Delegate generation and caching to the independent shared provider. Register the
specialization with its own manifest/settings/builder/tests only when implemented.
Test ordered typed actions, seed replay, disjoint partition streams and delegation.
Generated sequences and caches use configured artifact/cache roots.
