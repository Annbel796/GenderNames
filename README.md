# Name-based Gender Association: Multi-Source Data Enrichment

**Portfolio project | Python · SQL · Data Quality · External Data · Optional LLM · Evaluation**

A reproducible, privacy-conscious demonstration of a multistage data-enrichment pipeline. It tests how well different *name-associated* labels cover and match a **synthetic benchmark**. It **does not infer or verify a real person's gender identity**.

## Business problem

A generic dataset may contain missing categorical values. Instead of assuming an external API or an LLM is correct, this project implements an independent holdout test and measures coverage, disagreement and errors before deciding whether to accept enrichment. A real customer database is **not included**.

## Workflow

```text
Synthetic original dataset (record_id, fullname, known_gender)
        |
        +--> blind copy: record_id, fullname (remove label)
                  |                          |
                  |                          +--> independent external-only backtest
                  |                                   |
                  +--> internal reference             +--> join with original by record_id
                           |                          |    and measure coverage/accuracy
                      unresolved                       |
                           |                           v
                      external reference          evaluation.csv
                           |
                      unresolved
                           |
                      optional LLM (API; opt-in)
                           |
                    final_enriched.csv
                           |
                    compare against original
                           |
                  metrics.json + evaluation.csv
```

## Quick start

Requires **Python 3.10+**. No third-party libraries are required for the deterministic run.

```bash
python -m src.pipeline
python -m unittest discover -s tests -v
```

Generated outputs in `outputs/`:

| File | Meaning |
| --- | --- |
| `blinded_input.csv` | Copy stripped of known labels |
| `external_enriched.csv` | External-only estimates for **every** record |
| `final_enriched.csv` | Internal → external → optional AI cascade, with source |
| `evaluation.csv` | Row-level comparison against the untouched original |
| `metrics.json` | Coverage, accuracy on classified records, mismatch rates, source counts |

## Optional AI experiment

```bash
pip install -r requirements-ai.txt
# Set OPENAI_API_KEY in your environment; never commit it.
python -m src.pipeline --ai openai
```

Use `OPENAI_MODEL` to select your supported API model. The optional implementation uses OpenAI Responses API + Pydantic structured output, and only calls the API for names unresolved by both references. `--ai off` (default) costs nothing and does not transmit names. AI output can be abstained on and is validated for name-part preservation. A low-confidence prediction is set to unknown.

> **Important:** the bundled 'external' CSV is a local **mock of an external provider**, not live data. Replacing it with a real provider requires separate integration, licensing review, rate limits, and privacy review. The AI stage was **not executed** in creating this portfolio example.

## Evaluation design

- Ground-truth field `known_gender` exists **only in the evaluation original** and is never sent to either lookup or AI predictor.
- `-1` means **unknown**. Unknown rows reduce coverage but are excluded from accuracy-on-classified; report both to prevent misleading results.
- The cascade and the independent external-only benchmark answer **different questions**.
- External lookup can disagree with the original label; disagreement is not evidence of anyone's real identity.
- Casefolded first-token matching is a deliberately simple baseline: it fails on reversed and compound names. The LLM step experiments with more nuanced parsing.
- This is a tiny hand-designed example, **not a representative accuracy study**. The reference tables deliberately contain conflicting/ambiguous name associations.

## Privacy & responsible use

All names/labels are fabricated benchmark rows. No employer, customer, proprietary schema, internal endpoint, credentials, or production records appear here. Do not upload real personal data or send names to external services without lawful basis, notice, suitable agreements and a data-protection review. Names do not establish gender identity; name-based assignments may be unfair or culturally inaccurate. Never use this model for eligibility, discrimination, or important individual decisions. Prefer self-reported data when appropriate.

## Next improvements

1. Add reproducible train/test splits and much larger diverse evaluation data.
2. Measure per-locale coverage, abstention and error rates; calibrate confidence.
3. Add an adapter interface for a licensed external provider, caching, retry limits and request logging without personal data.
4. Add visualizations to a notebook or BI dashboard, including a confusion matrix.
5. Add CI tests and a small DuckDB/Snowflake example for bulk comparison.

## Attribution

This is a **generalized portfolio reconstruction** from a data-quality/enrichment workflow concept. It is not a reproduction of proprietary company code or data. Designed for demonstration, learning, and evaluation.
