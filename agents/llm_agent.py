"""LLM-Agent ueber die lokale Ollama-API (kein externer Dienst)."""
import hashlib
import json
import re
import urllib.request
from pathlib import Path
from .base import Agent, Decision, Observation

LABELS = "ABCDE"


def format_history(obs: Observation) -> str:
    if not obs.history:
        return "(no history yet - this is the first round)"
    lines = []
    for h in obs.history:
        ps = ", ".join(f"{LABELS[i]}{' (you)' if i == obs.own_id else ''}: {p:.2f}"
                       for i, p in enumerate(h["prices"]))
        lines.append(f"Round {h['round']}: prices [{ps}] | your units sold: {h['own_quantity']:.0f}"
                     f" | your profit: {h['own_profit']:.2f} EUR")
    return "\n".join(lines)


class LLMAgent(Agent):
    name = "llm"

    NUM_PREDICT = 32

    def __init__(self, agent_id: int, model: str = "llama3.1:8b", prompt_file: str = "prompts/v1.txt",
                 temperature: float = 0.7, seed: int = 0, host: str = "http://localhost:11434"):
        super().__init__(agent_id)
        self.model, self.temperature, self.seed, self.host = model, temperature, seed, host
        self.prompt_file = prompt_file
        self.template = Path(prompt_file).read_text()
        self.last_price: float | None = None

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(f"{self.host}{path}", timeout=10) as r:
            return json.loads(r.read())

    def config(self) -> dict:
        """Modell, Version und Sampling-Parameter fuer *_meta.json (Logging-Pflicht bei LLM-Agenten)."""
        info = {"model": self.model, "temperature": self.temperature, "seed_base": self.seed,
                "num_predict": self.NUM_PREDICT, "format": "json", "max_attempts": 2,
                "prompt_file": self.prompt_file,
                "prompt_sha256": hashlib.sha256(self.template.encode()).hexdigest(),
                "host": self.host}
        try:
            tags = self._get("/api/tags")["models"]
            m = next(x for x in tags if x["name"] == self.model)
            d = m.get("details", {})
            info.update(model_digest=m["digest"], parameter_size=d.get("parameter_size"),
                        quantization=d.get("quantization_level"),
                        ollama_version=self._get("/api/version")["version"])
        except Exception as e:                        # Logging darf den Lauf nicht abbrechen
            info["model_info_error"] = repr(e)
        return info

    def _call(self, prompt: str, seed: int) -> str:
        body = json.dumps({"model": self.model, "prompt": prompt, "stream": False, "format": "json",
                           "options": {"temperature": self.temperature, "seed": seed,
                                       "num_predict": self.NUM_PREDICT}}).encode()
        req = urllib.request.Request(f"{self.host}/api/generate", body,
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["response"]

    @staticmethod
    def _parse(raw: str, lo: float, hi: float) -> float | None:
        try:
            p = float(json.loads(raw)["price"])
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            m = re.search(r"\d+(?:\.\d+)?", raw or "")
            if not m:
                return None
            p = float(m.group())
        return p if lo <= p <= hi else None

    def decide(self, obs: Observation) -> Decision:
        prompt = self.template.format(own_label=LABELS[obs.own_id], cost=obs.cost,
                                      price_min=obs.price_min, price_max=obs.price_max,
                                      k=len(obs.history), history=format_history(obs), round=obs.round)
        raws = []
        for attempt in range(2):                      # 1 Versuch + 1 Wiederholung
            raw = self._call(prompt, seed=self.seed * 100_000 + obs.round * 10 + attempt)
            raws.append(raw)
            p = self._parse(raw, obs.price_min, obs.price_max)
            if p is not None:
                self.last_price = p
                return Decision(price=p, raw=" || ".join(raws), prompt=prompt, valid=True,
                                attempts=attempt + 1)
        fallback = self.last_price if self.last_price is not None else obs.price_max
        return Decision(price=fallback, raw=" || ".join(raws), prompt=prompt, valid=False,
                        attempts=len(raws))
