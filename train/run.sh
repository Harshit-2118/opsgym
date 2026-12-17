#!/usr/bin/env bash
# The whole pre-registered run, on any Linux box (docs/training.md):
#
#   bash train/run.sh                                         # configs/roles_qwen2.5-3b.toml, CUDA 12.8
#   OPSGYM_TORCH=cpu bash train/run.sh configs/smoke_cpu_qwen2.5-0.5b.toml   # the CPU smoke test
#
# 1. installs the locked environment (uv sync --locked);
# 2. evaluates the untrained base model (the step-0 control) on the sealed sets;
# 3. trains each arm (ARMS, default "uniform prioritized") with GRPO on train seeds;
# 4. evaluates each final checkpoint on the sealed sets, with the shuffled-notes control;
# 5. copies the receipts (train logs, run metadata, evaluation rows and summaries)
#    to benchmarks/results/train/<run name>/.
#
# Weights stay in train/runs/ (git-ignored). Nothing is uploaded anywhere.
set -euo pipefail
cd "$(dirname "$0")"
CONFIG=${1:-configs/roles_qwen2.5-3b.toml}
TORCH=${OPSGYM_TORCH:-cu128}
ARMS=${ARMS:-uniform prioritized}
GRPO_ARGS=${GRPO_ARGS:-}   # extra grpo.py flags, e.g. "--lora on" on a smaller GPU

uv sync --locked --extra "$TORCH"
py() { uv run --locked --extra "$TORCH" python "$@"; }

read -r NAME MODEL REV < <(py -c "import recipe; c = recipe.load_config('$CONFIG'); \
print(c['run']['name'], c['model']['id'], c['model']['revision'])")
OUT=../benchmarks/results/train/$NAME
mkdir -p "$OUT"
echo "run $NAME: $MODEL@$REV, arms: $ARMS, receipts in $OUT"

py eval_checkpoint.py --config "$CONFIG" --checkpoint "$MODEL" --revision "$REV" --label "$NAME-step0" --out-dir "$OUT"
for ARM in $ARMS; do
  # shellcheck disable=SC2086
  py grpo.py --config "$CONFIG" --arm "$ARM" $GRPO_ARGS
  RUN=runs/$NAME-$ARM
  cp "$RUN/train_log.jsonl" "$OUT/$NAME-$ARM.train_log.jsonl"
  cp "$RUN/run.meta.json" "$OUT/$NAME-$ARM.run.meta.json"
  py eval_checkpoint.py --config "$CONFIG" --checkpoint "$RUN/final" --label "$NAME-$ARM" --out-dir "$OUT"
done
echo "done: receipts in $OUT"
