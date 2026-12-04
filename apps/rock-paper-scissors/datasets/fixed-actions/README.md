# Rock-paper-scissors fixed actions

Scaffold for independent `rps-fixed-actions` / `rps_fixed_actions`.
Future `RpsFixedActionsSettings` and `RpsFixedActionsBuilder` bind the reusable
`FixedActionsBuilder[Gesture]` to `rock_paper_scissors.game.STANDARD_GAME.catalogue`.
Settings declare a required Gesture, finite count and schema identity. No default
choice is selected here; a future application default must be explicit.

The builder delegates repetition and cache validation to `fixed-actions`. Add its
manifest, settings, builder, typing marker and tests together when implemented.
Tests must verify exact extent, incompatible actions and delegation without a
second repetition algorithm. Use the app's partition recipes and separate artifact
storage; this directory holds maintained definitions only.
