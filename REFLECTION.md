# Reflection

**Student:** Shehryar Ali

**What went wrong.** My first version ended with `ClientError: 404 NOT_FOUND ... gemini-2.5-flash-lite is no longer available to new users`. I changed the model name in the cell where I thought it was set, but the same error came back. The cause was that my notebook had several cells that each defined `run_agent`. Python kept running an older copy that still named the retired model, so my edit never took effect.

**How I fixed it.** I did three things. First, I stopped relying on one model name: the code now keeps a list of models and moves to the next one if Google answers `404`, so a retired model cannot crash the agent again. Second, I rebuilt the notebook so every function is defined exactly once and the cells run in order from top to bottom. Third, I tested the whole notebook against a scripted fake LLM before trusting it. That test also caught a second bug I had not noticed: my data-folder code used `__file__`, which does not exist in Colab, so it would have crashed on the first tool call there.

**A design change I made after reading the brief.** I first asked for approval only when an action looked risky (a session over 3 hours or on a weekend). The brief says a human must approve *any* action that sends, deletes or changes something, so I changed the rule: every booking and every cancellation now waits for a yes, and long or weekend sessions just get an extra warning in the approval box.

**What I learned.** The LLM should only *propose* actions. My own code checks the arguments, decides whether a human must approve, and runs the tool. Keeping that gate outside the model means it cannot be skipped, and a denied action never runs.
