"""Human explanations shared by existing entries and new policy templates."""

from dataclasses import dataclass

from rock_paper_scissors.library.creation.identity import PolicyKind


@dataclass(frozen=True, slots=True)
class PolicyDocumentation:
    label: str
    description: str


POLICIES: dict[PolicyKind, PolicyDocumentation] = {
    PolicyKind.PPO: PolicyDocumentation(
        "Pretrained PPO",
        "Uses the greedy actor of a PPO-trained network to choose a move from its last eight rounds. Training used a cycling opponent. Its weights stay fixed during the match.",
    ),
    PolicyKind.DQN: PolicyDocumentation(
        "Pretrained DQN",
        "Estimates the value of each move using a deep Q-network trained against a cycling opponent. It plays the highest-valued move and uses the last eight completed rounds.",
    ),
    PolicyKind.FIXED: PolicyDocumentation(
        "Fixed choice",
        "Always plays the configured rock, paper or scissors. It ignores previous rounds "
        "and never learns; useful as a predictable baseline for practicing counters.",
    ),
    PolicyKind.RANDOM: PolicyDocumentation(
        "Random actions",
        "Samples rock, paper or scissors uniformly on each round, independently of past "
        "moves. A seed makes the sequence repeatable; it does not learn from you.",
    ),
    PolicyKind.MIRROR_LAST: PolicyDocumentation(
        "Mirror last move",
        "Copies your previous move. It opens with rock and starts with empty memory "
        "each match; a repeating input sequence can make it predictable.",
    ),
    PolicyKind.COUNTER_LAST: PolicyDocumentation(
        "Counter last move",
        "Plays the best response to your previous move: paper against rock, scissors "
        "against paper, or rock against scissors. It opens with rock and resets each match.",
    ),
    PolicyKind.WIN_STAY_LOSE_COUNTER: PolicyDocumentation(
        "Win: stay; lose: counter",
        "Repeats its own move after a win or draw. After losing, it counters your last "
        "move. It opens with rock and uses only the latest completed round.",
    ),
    PolicyKind.IMITATE_WINNER: PolicyDocumentation(
        "Imitate winner",
        "Keeps its own move after a win or draw and copies your move after losing. "
        "It opens with rock; its private round memory resets for each match.",
    ),
    PolicyKind.CUMULATIVE_FREQUENCY: PolicyDocumentation(
        "Cumulative frequency response",
        "Counts all your moves in the current match and chooses the move with the "
        "highest expected reward against that distribution. It opens with rock; "
        "older evidence keeps its influence until the match ends.",
    ),
    PolicyKind.WINDOWED_FREQUENCY: PolicyDocumentation(
        "Windowed frequency response",
        "Best responds to the distribution of your most recent moves inside a fixed "
        "window. Older moves are forgotten. A window of 1 counters your last move; "
        "it opens with rock and resets each match.",
    ),
    PolicyKind.RECENCY_WEIGHTED: PolicyDocumentation(
        "Recency-weighted response",
        "Best responds to your recent moves, giving newer moves greater weight inside "
        "the configured window. It opens with rock, forgets moves outside the window "
        "and resets its evidence each match.",
    ),
    PolicyKind.OUTCOME_CONDITIONED: PolicyDocumentation(
        "Outcome-conditioned response",
        "Predicts your next move from what you previously played after your own wins, "
        "losses or draws. With no evidence for that outcome, it uses your overall "
        "move frequencies. It opens with rock and resets each match.",
    ),
    PolicyKind.TRANSITION_RESPONSE: PolicyDocumentation(
        "Transition response",
        "Learns which move you tend to play after each of your previous moves, then "
        "best responds to that forecast. Unseen transitions fall back to overall "
        "move frequencies. It opens with rock and resets each match.",
    ),
    PolicyKind.CONTEXT_MATCHING: PolicyDocumentation(
        "Context-matching response",
        "Looks for repeated sequences of both players' moves in its retained window. "
        "It uses the longest recent context with enough observed successors, backs "
        "off to shorter contexts or move frequencies, and opens with rock. Its window resets each match.",
    ),
    PolicyKind.SARSA: PolicyDocumentation(
        "Adaptive SARSA",
        "Learns action values during play from completed rounds, using the next action "
        "it actually selects. Lookback counts recent moves by both players and is fixed "
        "when the policy is constructed. Every new match starts with an untrained table; "
        "saving this definition saves settings, not learned values. Use explicit training "
        "to export a reusable table. Larger lookbacks grow the table exponentially.",
    ),
    PolicyKind.Q_LEARNING: PolicyDocumentation(
        "Adaptive Q-learning",
        "Learns action values during completed rounds using the best estimated next "
        "action value. Lookback counts both players' recent moves and is fixed at "
        "construction. Every new match starts untrained; saving a definition persists "
        "settings, not learned values. Explicit training exports reusable tables. "
        "Larger lookbacks grow the table exponentially.",
    ),
    PolicyKind.FROZEN_SARSA: PolicyDocumentation(
        "Saved SARSA table",
        "Loads an exported SARSA inference table and chooses greedily from its saved "
        "values. Lookback, precision, game and compatible player seat come from the "
        "artifact and cannot be overridden here. It tracks round context without "
        "learning or modifying the source file.",
    ),
    PolicyKind.FROZEN_Q_LEARNING: PolicyDocumentation(
        "Saved Q-learning table",
        "Loads an exported Q-learning inference table and chooses greedily from its "
        "saved values. The artifact determines lookback, precision, game and compatible "
        "seat. It tracks round context without further learning; the table file stays unchanged.",
    ),
}


def description(kind: str, custom: str) -> str:
    explanation = POLICIES[PolicyKind(kind)].description
    return (
        explanation
        if not custom.strip() or custom == explanation
        else f"{custom}\n\n{explanation}"
    )
