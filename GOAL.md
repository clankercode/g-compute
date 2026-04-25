# Team-MoE AutoResearch Goal

Find whether a tiny language model with a learned conjecture/refutation team loop can outperform dense and vanilla MoE baselines under the same short Colab budget.

Core invariant:

- Select a team from a larger expert pool.
- Use worker experts that exchange compact messages during internal thinking.
- Use at least one coordinator/judge expert that makes the final prediction.
- Preserve message-passing deliberation even when the hill-climber changes architecture details.

Initial prototype:

- causal LM objective;
- fixed 5-minute training budget on Colab;
- per-sequence team selection;
- 3 workers plus 1 judge;
- 2 deliberation rounds;
- continuous vector messages;
- validation loss/perplexity as the keep/revert metric.

The hill-climber may edit experiment model, training, and config code. It must not edit runner, setup, auth, billing, or orchestration code during autonomous cycles.

