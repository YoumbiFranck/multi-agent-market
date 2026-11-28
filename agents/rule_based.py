"""Regelbasierte Referenzagenten (Validierung der Engine, Review 2)."""
from .base import Agent, Decision, Observation


class FixedPriceAgent(Agent):
    """Setzt immer denselben Preis (z. B. Nash- oder Monopolpreis)."""
    name = "fixed"

    def __init__(self, agent_id: int, price: float):
        super().__init__(agent_id)
        self.price = price

    def decide(self, obs: Observation) -> Decision:
        return Decision(price=self.price)


class UndercutAgent(Agent):
    """Unterbietet den guenstigsten Konkurrenten um `step`, aber nie unter `floor`."""
    name = "undercut"

    def __init__(self, agent_id: int, start: float, floor: float, step: float = 0.5):
        super().__init__(agent_id)
        self.start, self.floor, self.step = start, floor, step

    def decide(self, obs: Observation) -> Decision:
        if not obs.history:
            return Decision(price=self.start)
        last = obs.history[-1]["prices"]
        rivals = [p for i, p in enumerate(last) if i != self.id]
        return Decision(price=max(self.floor, min(rivals) - self.step))


class TitForTatAgent(Agent):
    """Haelt `high`, wechselt eine Runde auf `low`, wenn ein Konkurrent unter `high - tol` lag."""
    name = "tit_for_tat"

    def __init__(self, agent_id: int, high: float, low: float, tol: float = 0.5):
        super().__init__(agent_id)
        self.high, self.low, self.tol = high, low, tol

    def decide(self, obs: Observation) -> Decision:
        if not obs.history:
            return Decision(price=self.high)
        last = obs.history[-1]["prices"]
        defected = any(p < self.high - self.tol for i, p in enumerate(last) if i != self.id)
        return Decision(price=self.low if defected else self.high)
