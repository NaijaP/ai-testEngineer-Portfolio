# DeepEval triage workflow

What happens when this command runs, from the terminal to the final `[PASS]` / `[FAIL]`:

```
python -m flaky_test_triage_agent.evals.eval_triage_deepeval
```

Run it from the `ai-agents` folder with its venv active. Note: **no `.py`** at the end of the module name.

## The flow, step by step

```
┌────────────────────────────────────────────────────────────────────────┐
│ 0. IMPORTS (before anything runs)  agent.py -> graph.py                │
├────────────────────────────────────────────────────────────────────────┤
│  • graph.py runs top to bottom as soon as it is imported:              │
│      - builds the FAISS index from data/flaky_patterns.json            │
│      - creates the Gemini model object via get_llm()                   │
│      - compiles the LangGraph app (agent <-> tools)                    │
│  • This is why the [INFO] index logs appear first and why              │
│    GOOGLE_API_KEY must be set even before any call is made             │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 1. FILE: evals/eval_triage_deepeval.py  (main)                         │
├────────────────────────────────────────────────────────────────────────┤
│  • Creates the GEval metric with model=LLMJudge()                      │
│  • build_test_cases() reads golden_triage_cases.json                   │
│  • For EVERY golden case it runs the agent first:                      │
│       output = triage(results_path)                                    │
│  • Only after all agent runs are done does main() start judging        │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 2. FILE: agent.py  triage()                                            │
├────────────────────────────────────────────────────────────────────────┤
│  • Receives the XML path (from the golden case, not DEMO_FIXTURE)      │
│  • Builds the messages: [SYSTEM prompt, HumanMessage(path)]            │
│  • result = app.invoke(...)  <- starts the LangGraph loop              │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 3. graph.py  node 'agent'  (model call #1)                             │
├────────────────────────────────────────────────────────────────────────┤
│  • call_model(state): Gemini reads the system rules + the path         │
│  • It only ASKS for a tool: parse_failures_from_report                 │
│    (the model never runs anything; your Python does)                   │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 4. graph.py  node 'tools'  (parse the report)                          │
├────────────────────────────────────────────────────────────────────────┤
│  • should_continue() sees a tool call -> routes to 'tools'             │
│  • parse_failures_from_report(path):                                   │
│      - directory -> glob('**/*.xml'); single file -> [path]            │
│      - _failures_in_file(): finds each failed <testcase>, strips the   │
│        Aria snapshot, keeps message + failing code line + location     │
│  • The clean text block is added to the conversation history           │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 5. graph.py  node 'agent'  (model call #2)                             │
├────────────────────────────────────────────────────────────────────────┤
│  • Gemini reads the extracted failures                                 │
│  • It asks for search_known_flaky_patterns, once per failure           │
│    (with 2 failures: 2 searches, often in the same turn)               │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 6. graph.py  node 'tools'  (search the patterns)                       │
├────────────────────────────────────────────────────────────────────────┤
│  • search_known_flaky_patterns(error_signature) runs per request:      │
│      flaky_pattern_store.search(error_signature, top_k=2)              │
│  • FAISS returns the 2 closest patterns as '[title] text'              │
│  • Results are added to the conversation history                       │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 7. graph.py  node 'agent' -> END  (model call #3)                      │
├────────────────────────────────────────────────────────────────────────┤
│  • Gemini weighs: its rules vs the failure text vs matched patterns    │
│  • Writes the verdict per test: SAFE_TO_RETRY / NEEDS_HUMAN_REVIEW     │
│  • No more tool calls -> should_continue() returns END                 │
│  • triage() returns the last message's .text to the eval               │
└────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 8. FILE: evals/eval_triage_deepeval.py  (the judging)                  │
├────────────────────────────────────────────────────────────────────────┤
│  • Builds LLMTestCase(input, actual_output, expected_output)           │
│       expected_output = 'expected_verdict_contains' from the golden    │
│  • assert_test(test_case, [verdict_correctness]):                      │
│      - GEval turns the criteria into evaluation steps                  │
│      - the LLMJudge scores the verdict 0..1 (pass at >= 0.5)           │
│  • Prints [PASS] or [FAIL]; the score + reason show only on FAIL       │
└────────────────────────────────────────────────────────────────────────┘
```

Steps 5 and 6 repeat once per failed test. Steps 3 to 7 together are one run of the LangGraph loop
(`agent -> tools -> agent -> tools -> agent -> END`).

## Two different model jobs (same Gemini model, via `shared/llm.py`)

| Job | Where | What it does |
|---|---|---|
| **The agent's brain** | steps 3, 5, 7 | Decides which tool to ask for and writes the verdict |
| **The judge** | step 8 | Grades the agent's text against the expected verdict |

Trade-off to be able to explain: the judge and the agent are the same model family, so a shared blind
spot would go unnoticed. It is acceptable here because the judge grades against an expected answer
(the golden) instead of solving the task itself.

## Which file does what

| File | Role in this flow |
|---|---|
| `agent_evals/agent_flaky_test_triage/eval_triage_deepeval.py` | The eval: runs the agent on each golden case, then judges the output |
| `agent_evals/agent_flaky_test_triage/golden_triage_cases.json` | The answer key: `results_path` (input) and `expected_verdict_contains` (expected output) |
| `agent_evals/agent_flaky_test_triage/fixtures/*.xml` | Frozen pytest XML reports used as the input. Never edited, only added to |
| `agent_for_flakyTest_triage.py` | `triage()`: sends the system prompt and the path into the graph |
| `graph_for_flakyTest_triage.py` | The LangGraph loop, the two tools, the FAISS pattern store, the model |
| `data/flaky_patterns.json` | The agent's knowledge: failure patterns and whether to retry |
| `shared/llm.py` | One place that decides which model is used |
| `shared/deepeval_judge.py` | Wraps that model so DeepEval can use it as the judge |

## Good to know

- `DEMO_FIXTURE` in `agent_for_flakyTest_triage.py` is only used by `python -m flaky_test_triage_agent.agent --demo`.
  The eval takes its path from the golden file instead.
- The model is not deterministic and Gemini ignores `temperature`, so run the eval more than once
  before trusting a result.
- This eval tests the whole agent. The search layer is checked separately by
  `eval_retrieval.py` (exact match, free) and `eval_retrieval_relevance.py` (LLM judge), so a red
  result here can be traced to the search or to the model's reasoning.