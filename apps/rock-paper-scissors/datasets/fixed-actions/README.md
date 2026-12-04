# Rock-paper-scissors fixed-actions

Independent distribution `rps-fixed-actions`, import `rps_fixed_actions`.
`RpsFixedActionsSettings` composes the matching provider settings under `provider`;
`RpsFixedActionsBuilder` binds the application's `Gesture` and `STANDARD_GAME.catalogue`.
Generation, validation and provenance delegate to the reusable provider.

The finite count and required choice are required. Nested environment fields use
`RPS_FIXED_ACTIONS_PROVIDER__...`.
Tests cover delegation, concrete actions and environment settings. No caching,
CLI command, training integration or default action/seed is added here.
