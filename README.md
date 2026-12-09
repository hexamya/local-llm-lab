# Local LLM Lab

A small, reproducible CPU inference laboratory for open-weight models using Ollama and GitHub Actions. No paid inference API, no personal data, no persistent model server.

## Run on GitHub

Open Actions → Local LLM benchmark → Run workflow. Start with `qwen3.5:2b`. The job installs Ollama, downloads a single model, and runs five synthetic tests. Download the JSON and Markdown results from the run's artifacts; the summary also shows speed and memory. Runs are manual (except explicit one-time comparison commits) and limited to 25 minutes. Check GitHub usage and policies before running. Standard public runners are free subject to applicable limits and terms; private runners consume account compute allowance.

## Local run (Linux)

Install Ollama from its official site. Start `OLLAMA_NO_CLOUD=1 ollama serve` on localhost, then run:

```bash
python -m unittest discover -s tests -v
python benchmark.py --model qwen3.5:2b
```

## Method

Compare 0.8B, 2B, 4B and 9B Qwen3.5 models with the same prompts, 2048 context, temperature zero and CPU-only settings. Non-thinking mode uses a 128-token generation limit; optional thinking mode uses 512 tokens (including reasoning), so quality and latency comparisons also reflect the different generation budgets. The model is unloaded between modes. TTFT measures first visible answer text; first_activity_seconds records the first thinking or answer event. The report retains final answers only. Thinking-mode throughput counts all generated tokens, including reasoning. Select off, on or both in the manual workflow. Model tags may change; the report records the resolved digest and runtime version. TTFT is client-observed and includes cold loading when applicable; tokens/s uses Ollama's generation metrics. Peak memory is sampled system-wide, not model process RSS. Three toy tests are scored automatically; Persian summary and agent recommendation require human review. These are smoke tests, not comprehensive quality benchmarks. No credentials or real notes should be used in a public repo. Ollama installation follows the official installer; this first version does not pin the installer version.
