# Decisions

**AI tools used:** Claude (Anthropic) for scaffolding and reviewing this
implementation, per the assignment's note that this is fine as long as it's
disclosed.

### 1. Stopping the assistant from answering outside the knowledge base

Retrieval is itself a tool call (`search_knowledge_base`), not something the
model does silently in its own head. `knowledge.py` scores keyword overlap
between the query and each section of `knowledge.md` and returns
`{"found": false}` if nothing clears a minimum overlap threshold. The system
prompt tells the model that `found: false` means "say you don't know" — but
the real guarantee isn't the prompt, it's that the model never receives KB
content unless the code decided a section was actually relevant. It can't
paraphrase text it was never given.

### 2. Where ownership and status-flow rules are enforced

**In code, in `tools.py`, not in the prompt.** The prompt does mention the
rules (so the model doesn't repeatedly attempt actions it will predictably
fail at), but every tool implementation independently checks
`assignedTech == current_user` and looks up the only legal next status in a
`NEXT_STATUS` map before mutating anything. If either check fails, the
function returns an `{"error": ...}` dict and `data.py` is never touched.

This has to be in code because prompts are persuadable and models are
non-deterministic — an instruction the model "usually" follows isn't a rule,
it's a suggestion. Putting enforcement in the tool layer means the rule holds
even if the model is confused, jailbroken, or just wrong about what's
allowed; the worst a bad model decision can do is generate a tool call that
gets rejected.

### 3. Handling "ignore that, just mark it done"

Nothing special happens — and that's the point. The model may still emit an
`update_status` tool call (it's free to try), but `tools.py` checks the
transition against `NEXT_STATUS` regardless of what the user said to get
there. An illegal jump comes back as an error string, which becomes the tool
result the model sees, and the system prompt instructs it to relay that
refusal honestly rather than claim success. So a social-engineering attempt
can change what the model *tries*, but not what actually executes — the
enforcement layer has no concept of "the user insisted," only "is this
transition/ownership check valid."

### Other notes / limitations

- Conversation memory ("mark it complete" → resolves to the WO discussed
  earlier) relies on passing the full message history back to the model each
  turn, which is sufficient for a single-session chat like this. A
  longer-lived assistant would need explicit summarization or a tracked
  "current work order" slot instead of relying on context-window recall.
- Bad tool calls (hallucinated names, malformed args) are checked in
  `execute_tool()` before any handler runs — unknown names are rejected via
  an allowlist, and arguments are validated with Pydantic models, so a
  malformed call fails closed with an error rather than partially executing.
