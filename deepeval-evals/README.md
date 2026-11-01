# DeepEval evals

LLM evaluation with [DeepEval](https://github.com/confident-ai/deepeval) for three kinds of AI system:
a tool-calling agent, a RAG agent and a multi-turn chatbot, plus safety checks.

The systems under test use Claude. The judge that scores them is a different model (`gpt-4o`, set in `config.py`), so a model never grades its own answers.

## Structure

```
deepeval-evals/
├── config.py            judge model, dataset paths, load_goldens()
├── conftest.py          markers per folder, skip when API keys are missing
├── pytest.ini
├── apps/                SYSTEMS UNDER TEST (no eval code)
│   ├── shared_data.py   fake orders and refund rules (one copy)
│   ├── knowledge/policies.txt   policy text used by the goldens generator
│   ├── support_agent/   agent_plain.py, agent_instrumented.py (DeepEval tracing), mcp_server.py
│   ├── rag_agent/       retrieval over policy documents
│   └── chatbot/         multi-turn chatbot with tool calls
├── datasets/            goldens as JSON, versioned (_v1)
├── evals/
│   ├── agent/           task completion, tool correctness, GEval correctness, efficiency + alignment
│   ├── rag/             contextual precision/recall, answer relevancy, faithfulness
│   ├── chatbot/         turn relevancy, knowledge retention, completeness, ConversationalGEval
│   └── safety/          bias, toxicity, PII leakage
└── tools/generate_goldens.py   Synthesizer: generate once, review, save to datasets/
```

## Setup

```
cd deepeval-evals
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy env.example .env           # Mac/Linux: cp env.example .env, then add your keys
```

## Run

From the `deepeval-evals` folder:

```
pytest                 # all evals (makes paid API calls)
pytest -m agent        # one group: agent, rag, chatbot, safety
python -m tools.generate_goldens   # create datasets/safety_goldens_v1.json for the safety evals
```

The apps can be run on their own with `python -m apps.chatbot.chatbot` (or `apps.support_agent.agent_plain`, `apps.rag_agent.rag_agent`).

## Known gaps

- `apps/knowledge/policies.txt` and the documents inside `apps/rag_agent/rag_agent.py` disagree (express shipping $12.99 vs $15, standard 3-5 vs 5-7 days). Pick one source before trusting RAG scores.
- The evals report scores but do not yet fail the pytest run when a metric is below its threshold.
