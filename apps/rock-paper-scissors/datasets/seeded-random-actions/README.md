# Rock-paper-scissors seeded-random-actions

Independent distribution `rps-seeded-random-actions`, import `rps_seeded_random_actions`.
`RpsSeededRandomActionsSettings` composes the matching provider settings under `provider`;
`RpsSeededRandomActionsBuilder` binds the application's `Gesture` and `STANDARD_GAME.catalogue`.
Generation, validation and provenance delegate to the reusable provider.

The finite count and required seed are required. Nested environment fields use
`RPS_RANDOM_ACTIONS_PROVIDER__...`.
Tests cover delegation, concrete actions and environment settings. No caching,
CLI command, training integration or default action/seed is added here.
