"""Agenten-Schnittstelle: Agenten sehen nur ihre Beobachtung und liefern einen Preis."""
from dataclasses import dataclass, field


@dataclass
class Observation:
    round: int                      # aktuelle Runde (1-basiert)
    own_id: int
    cost: float
    price_min: float
    price_max: float
    # Historie der letzten k Runden, aelteste zuerst: je Runde Preise aller Firmen,
    # eigener Absatz und eigener Gewinn
    history: list = field(default_factory=list)


@dataclass
class Decision:
    price: float
    raw: str | None = None          # Rohantwort (LLM) fuer das Logging
    prompt: str | None = None
    valid: bool = True
    attempts: int = 1               # Anzahl LLM-Aufrufe (1 = erster Versuch gueltig)


class Agent:
    name = "base"

    def __init__(self, agent_id: int):
        self.id = agent_id

    def config(self) -> dict:
        """Parameter des Agenten fuer *_meta.json."""
        return {k: v for k, v in vars(self).items() if isinstance(v, (int, float, str))}

    def decide(self, obs: Observation) -> Decision:
        raise NotImplementedError
