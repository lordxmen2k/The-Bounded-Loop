# Figures — the computed figure plan

Thirty-four figures, every one computed by `build/make_figures.py`.
No screenshots, no hand-drawn artefacts, and no number in any of them that is
not read from the verified ledger in `research/` or computed from values that
are. The canvas is 4.6 inches wide, which is the text measure at this trim,
and each figure is included at `\textwidth` with no scaling.

- **fig_taxonomy** (Part I) — The RSI taxonomy: what is a recursive loop, and what is not
- **fig_not_rsi** (Part I) — The neighbours of RSI, and the test that separates them
- **fig_openness** (Part I) — The three openness classes, and what each publishes and withholds
- **fig_reproduce** (Part I) — The components a model must publish for a third party to check it
- **fig_recursion** (Part II) — Fixed points of a self-referential map, drawn
- **fig_godel** (Part II) — The Godel machine's rewrite cycle: proof, certificate, acceptance
- **fig_search** (Part II) — Intelligence as optimal search over programs
- **fig_bottleneck** (Part II) — The bottleneck: what must stay fixed for a learner to learn
- **fig_nfl** (Part II) — Search cost against horizon, with the search that does not pay marked
- **fig_step** (Part III) — The four phases of an improvement step, and the four places a loop fails
- **fig_selfplay** (Part III) — Self-play: the opponent distribution that moves with the learner
- **fig_star** (Part III) — The STaR filter: generated solutions screened by a rationalisation check
- **fig_selfreward** (Part III) — The self-rewarding loop, and the fixed preference data behind it
- **fig_program_search** (Part III) — Program search under a hard evaluator
- **fig_test_time** (Part III) — The improvement axes that leave the weights alone
- **fig_dgm** (Part III) — The Darwin Godel Machine: an archive as memory across iterations
- **fig_record** (Part IV) — What improved, and by how much: the empirical ledger
- **fig_auditability** (Part IV) — For each result in the record, what a third party could check
- **fig_economics** (Part IV) — Compute per iteration against total gain, with diminishing returns
- **fig_saturation** (Part IV) — Saturation and the moving target
- **fig_goodhart** (Part V) — Goodhart's law as the gap between the true objective and the measured one
- **fig_hacking** (Part V) — Reward hacking: the verifier satisfied without the task being done
- **fig_collapse** (Part V) — The collapse curve of recursively generated data
- **fig_misalignment** (Part V) — Progressive misalignment across distillation rounds
- **fig_sycophancy** (Part V) — The agreeable model: a feedback loop that rewards agreement
- **fig_safeguard_map** (Part VI) — The safeguard map: every failure and the safeguard that answers it
- **fig_anchor** (Part VI) — The fixed anchor: what is hash-pinned, and what it prevents
- **fig_capability** (Part VI) — The capability boundary: what the improver can reach and what it cannot
- **fig_bounded_loop** (Part VI) — The bounded loop: budgets, the improvement threshold, and convergence
- **fig_reversible** (Part VI) — Reversibility: checkpoints, the retained candidate, and rollback
- **fig_audit_chain** (Part VI) — The hash-chained audit trail, and what a third party can replay
- **fig_pipeline** (Part VII) — The reference implementation end to end
- **fig_selection** (Part VII) — The selection rule: three conditions, conjoined
