Answer from the numbers below only. Do NOT search the repository. Do not run any commands. Just answer.

Empirical pilot result, agentic TLA+ specification task, Claude Code, claude-sonnet-5, official token limit set to 250,000:
- Run killed at 35.7 s after 10 tool calls, termination_reason=token_limit, exit -9, agent produced nothing usable.
- Over 16 model invocations: input 28, cache_creation 60,834, cache_read 194,946, output 152. Total as counted 255,960. Excluding cache_read: 61,014.
- The evaluation system sums input + cache_creation + cache_read + output.

Policy document contains BOTH numbers: "the 250,000-token limit is an official accounting limit, not hard token isolation" and separately "production deployment must enforce a 90-minute wall clock, 20,000,000 model-token safety ceiling, and 300 tool calls". So 250,000 is an accounting/eligibility limit and 20,000,000 is the enforced kill ceiling. I conflated them and made 250,000 the enforced default, which kills every run.

ANSWER THESE, numbered, under 600 words total:

1. Which token accounting should a benchmark score on: (a) input+cache_creation+cache_read+output; (b) input+cache_creation+output, excluding cache reads; (c) output only; (d) dollar cost; (e) no token budget, only wall clock and tool calls? Pick one and give the one-sentence reason.
2. Given the pilot used 61,014 non-cache-read tokens across 16 invocations WITHOUT finishing, what enforced ceiling and what accounting limit would you set?
3. Codex CLI reports usage only post hoc while Claude reports per invocation. Does that asymmetry make a scored token budget indefensible across providers? If yes, what replaces it?
4. Is "token budgets are incomparable across agentic benchmarks unless the paper states how prompt caching is counted" a finding worth a paragraph in the paper, or a footnote?
5. One sentence I can put in the Limitations section about this.
