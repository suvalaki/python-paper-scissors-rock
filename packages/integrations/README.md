# Integration libraries

Each integration is an independent project under this group:

- [game-pettingzoo](game-pettingzoo/README.md) exposes the core environment through
  PettingZoo's Parallel API, with player-relative completed-history IDs.
- [game-skrl](game-skrl/README.md) composes skrl's published PettingZoo wrapper and
  validates its CPU tensor boundary into typed collection samples.

The group has no combined distribution. Public import names and dependencies stay
with each project. Neither project is a dependency of baseline gameplay. Learner
updates live in [skrl-policy-support](../skrl-policy-support/README.md), while
concrete policies remain under [policies](../policies/README.md).
