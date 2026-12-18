# Model and prompt evaluation

**Trigger** A model, retrieval strategy, prompt or tool contract changes.

**On-demand skills** Run `agents-kit route "LLM evaluation prompt regression"`. Load one evaluation guide and a safety guide if needed.

## Execution

1. Use `read_file` (<= 80 lines) to inspect the baseline and `configs/workflows/templates/eval-prompt-matrix.yaml`. Freeze model revision, sampling settings, judge rubric, dataset version and cost ceiling.
2. Use `edit_file` to add sanitized nominal, missing-context, adversarial and refusal cases. Hold out evaluation examples from tuning. Require exact checks for schemas and forbidden disclosures.
3. Delegate harness changes to `codex-dispatch --role impl --worktree --scope tests/evals`. Run baseline and candidate on identical inputs. Repeat stochastic cases and inspect judge disagreements.
4. Compare per-slice regressions, token cost and tail latency. Save case IDs and aggregate scores without raw user text.

## Verification gate

Run `python3 -m pytest -q tests/evals/test_rag_pipeline.py --tb=short` or the project harness. Example gates require faithfulness >=0.85, context recall >=0.80, mean prompt <4,000 tokens and zero safety failures. Block promotion on a missed gate.
