# RPS game definition

Independent `rps-game-definition` / `rps_game_definition` project. It owns Gesture,
the ordered three-choice catalogue, payoff specification and typed record aliases.
Dependencies are the engine and standard library only. The game CLI, concrete
policies and dataset bindings all consume this package with one-way imports.
`rock_paper_scissors.game` retains compatibility re-exports of the same objects.
