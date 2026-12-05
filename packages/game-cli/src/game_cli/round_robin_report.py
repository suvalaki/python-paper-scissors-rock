"""Per-match results and standings across both seats."""

from collections import Counter

from pydantic import BaseModel, computed_field


class Fixture(BaseModel):
    first: str
    second: str
    seed: int
    first_wins: int
    second_wins: int
    draws: int
    first_score: float
    second_score: float


class Standing(BaseModel):
    policy: str
    wins: int
    losses: int
    draws: int
    score: float


class RoundRobinReport(BaseModel):
    rounds: int
    fixtures: tuple[Fixture, ...]

    @computed_field
    @property
    def standings(self) -> tuple[Standing, ...]:
        wins: Counter[str] = Counter()
        losses: Counter[str] = Counter()
        draws: Counter[str] = Counter()
        scores: dict[str, float] = {}
        for match in self.fixtures:
            for name, won, lost, score in (
                (match.first, match.first_wins, match.second_wins, match.first_score),
                (match.second, match.second_wins, match.first_wins, match.second_score),
            ):
                wins[name] += won
                losses[name] += lost
                draws[name] += match.draws
                scores[name] = scores.get(name, 0.0) + score
        return tuple(
            Standing(
                policy=name,
                wins=wins[name],
                losses=losses[name],
                draws=draws[name],
                score=scores[name],
            )
            for name in sorted(scores, key=lambda name: (-scores[name], name))
        )

    @computed_field
    @property
    def win_percentages(self) -> dict[str, dict[str, float | None]]:
        names = [entry.policy for entry in self.standings]
        wins: Counter[tuple[str, str]] = Counter()
        played: Counter[tuple[str, str]] = Counter()
        for match in self.fixtures:
            for row, col, won in (
                (match.first, match.second, match.first_wins),
                (match.second, match.first, match.second_wins),
            ):
                wins[row, col] += won
                played[row, col] += match.first_wins + match.second_wins + match.draws
        return {
            row: {
                col: (
                    100 * wins[row, col] / played[row, col]
                    if played[row, col]
                    else None
                )
                for col in names
            }
            for row in names
        }

    def text(self) -> str:
        lines = [
            f"{len(self.fixtures)} matches, {self.rounds} rounds per match",
            "Policy\tWins\tLosses\tDraws\tScore",
        ]
        for entry in self.standings:
            lines.append(
                f"{entry.policy}\t{entry.wins}\t{entry.losses}\t{entry.draws}\t{entry.score:g}"
            )
        matrix = self.win_percentages
        lines.extend(
            [
                "",
                "Win % by opponent (row wins, both seats, draws included)",
                "Row / column\t" + "\t".join(str(i) for i in range(1, len(matrix) + 1)),
            ]
        )
        for index, (name, row) in enumerate(matrix.items(), 1):
            values = "\t".join(
                "-" if value is None else f"{value:.1f}" for value in row.values()
            )
            lines.append(f"{index} {name}\t{values}")
        return "\n".join(lines) + "\n"
