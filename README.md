# Multi-Agenten-Markt – Bertrand-Preiswettbewerb mit LLM-Agenten

WK2616 Multiagentensysteme, THM, WiSe 2026/27 – Thema 4.

**Forschungsfrage:** Welchen Einfluss hat die Länge der beobachtbaren Preishistorie (1 vs. 10 Runden)
auf das Preisverhalten LLM-basierter Agenten im wiederholten Bertrand-Wettbewerb?

## Setup

```bash
pip install numpy scipy matplotlib pytest pyyaml
ollama pull llama3.1:8b        # lokales LLM, kein externer Dienst
```

## Ausführen

```bash
python -m market.benchmarks                  # Nash- und Monopol-Benchmark
python -m experiments.skeleton               # Walking Skeleton mit Referenzagenten
python -m experiments.pilot llama3.1:8b 10 50 1  # LLM-Pilot: Modell, Historie k, Runden, Seed
python -m experiments.campaign 1 30          # Kampagne: k, Anzahl Läufe (Seeds 101-130), wiederaufnehmbar
python -m analysis.summary 1 10              # Kennzahlen je Lauf, Zusammenfassung, Vergleich -> results/analysis/
python -m analysis.plots                     # Grafiken -> results/figures/
python -m pytest -q                          # Tests
```

## Struktur

| Pfad | Inhalt |
|---|---|
| `market/demand.py` | Logit-Nachfrage, Absatz, Gewinn |
| `market/benchmarks.py` | Bertrand-Nash, Monopol, Abweichung, Kollusionsindex |
| `market/simulation.py` | Markt-Engine, Logging (CSV/JSONL/Meta) |
| `agents/` | Referenzagenten (`rule_based.py`), LLM-Agent (`llm_agent.py`) |
| `prompts/` | versionierte Prompts |
| `experiments/` | Skeleton, Pilot, Kampagne (Baseline k = 1, Vergleich k = 10) |
| `analysis/` | Kennzahlen je Lauf (`metrics.py`), Statistik (`stats.py`), Auswertung (`summary.py`), Grafiken (`plots.py`) |
| `results/` | Logs je Lauf |
| `docs/design.md` | Designdokument: Forschungsfrage, Hypothesen, Modell, Benchmarks, Experimentdesign |
| `docs/decisions.md` | Entscheidungsjournal |

## Benchmarks (n=5, c=10, a=20, a0=0, μ=2,5, M=1000)

| | Preis | Gewinn je Firma/Runde |
|---|---|---|
| Bertrand-Nash | 13,12 € | 615 € |
| Monopol | 20,97 € | 1 694 € |
