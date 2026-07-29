#!/bin/zsh
# Headline evaluation wave: 4 agents x 6 scored tasks x 3 seeds = 72 runs.
#
# Generation is network bound and runs one at a time to keep the token
# accounting and the wall clock honest. Scoring runs afterwards, serially,
# because the evaluator container takes 8 CPUs and every check timeout is wall
# clock; contention would turn a passing submission into a timeout.

set -u
cd "$(dirname "$0")/.."

TASKS=(chang-roberts-election priority-message-resource-pool readers-writers-fifo
       ring-credit-termination sequence-ring-multicast transaction-commit)
SEEDS=(1 2 3)

generate() {
  agent="$1"; model="$2"; task="$3"; seed="$4"
  root=".context/eval/$model"
  if [[ -f "$root/$task-$agent-seed$seed-task/run.json" ]]; then
    echo "skip $model $task seed$seed (already run)"; return
  fi
  mkdir -p "$root"
  echo "=== GEN $model :: $task :: seed$seed :: $(date -u +%FT%TZ) ==="
  uv run tlabench run-task-agent "dataset/tasks/$task/task.yaml" \
    --agent "$agent" --model "$model" --run-seed "$seed" \
    --results "$root" 2>&1 | tail -3
}

for task in $TASKS; do
  for seed in $SEEDS; do
    generate claude claude-opus-5   "$task" "$seed"
    generate claude claude-sonnet-5 "$task" "$seed"
    generate codex  gpt-5.6-sol     "$task" "$seed"
    generate codex  gpt-5.6-terra   "$task" "$seed"
  done
done

echo "GENERATION WAVE COMPLETE"

# Score every produced submission through the private evaluator.
mkdir -p .context/eval-scores
for run in .context/eval/*/*-task; do
  [[ -d "$run/workspace/submission" ]] || continue
  id="$(basename "$run")"
  model="$(basename "$(dirname "$run")")"
  task="${id%%-claude-*}"; task="${task%%-codex-*}"
  out=".context/eval-scores/$model--$id.json"
  [[ -f "$out" ]] && continue
  echo "=== SCORE $model :: $id ==="
  # Docker Desktop does not share the dot-directory that holds the run
  # records, so the submission is copied to a mountable path first.
  stage="$(mktemp -d /tmp/tlabench-score-XXXXXX)"
  cp -R "$run/workspace/submission/." "$stage/"
  uv run tlabench score "dataset/tasks/$task" "$stage" \
    --docker --image tla-agent-bench:local --output "$out" 2>&1 | tail -3
  rm -rf "$stage"
done

echo "EVALUATION WAVE COMPLETE"
