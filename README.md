# Local LLM Lab

Reproducible CPU inference experiments on open-weight Qwen models with Ollama and GitHub Actions. No paid inference API, real personal data, or persistent server.

## Agent evaluation v2

20 synthetic tasks covering exact arithmetic, structured extraction, dependencies, deadlines, uncertainty, Persian, cross-project reasoning, untrusted notes, multi-note synthesis and a longer notebook with distractors. Five cases per shard, four shards per inference mode. 8K context; 128 direct tokens or 2048 thinking tokens (reasoning included). Results include first visible answer latency, first activity, throughput, system peak RAM, hardware capacity, model digest, final answers, automatic checks and manual-review flags. Empty answers fail; truncated outputs are separately flagged. Manual tasks require human judgment. Throughput includes reasoning tokens. This is not a standardized benchmark. Previous runs used different context/budget and are not directly comparable.

## Run

Actions → Local LLM benchmark → Run workflow. Choose a model and mode. Automatic one-time comparison commit runs 9B in both modes. Up to two parallel jobs; 60-minute job cap and 50-minute benchmark step cap. Each selected shard downloads its model; artifacts are named by mode/shard and retained for 30 days. Each task is checkpointed to JSON and Markdown. Unselected mode jobs skip inference (they may still initialize unless filtered). 9B/8K is refused if pre-download available RAM is below 10000 MiB; this conservative check does not guarantee absence of OOM. Public runners are subject to GitHub policies and limits. Private repositories consume account allowance. Never add personal notes or credentials to this public project.

Local Linux example (with Ollama already running at localhost, cloud disabled):

```bash
python -m unittest discover -s tests -v
python benchmark.py --model qwen3.5:9b --context 8192 --thinking-budget 2048 --shard 1 --think
```

Model tags and the official installer can change; resolved model digest and Ollama version are recorded. Each shard starts cold on a separate runner. CPU model and runtime differences affect comparisons.
