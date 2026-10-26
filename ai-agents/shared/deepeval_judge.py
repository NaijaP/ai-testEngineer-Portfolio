"""The LLM judge used by every DeepEval eval in this repo.

DeepEval defaults to OpenAI for its judged metrics. Wrapping the same model the agents use
(via get_llm) means one API key covers both roles - the agent under test and the judge
grading it.

Trade-off, and a fair interview question: the judge and the agent are the same model
family, so a shared blind spot would go unnoticed. That is acceptable here because the
metrics grade against an expected_output or explicit criteria rather than asking the judge
to solve the task itself. Swapping the judge to a different provider is a change in
shared/llm.py.
"""
from deepeval.models import DeepEvalBaseLLM

from shared.llm import MODEL_NAME, get_llm


class LLMJudge(DeepEvalBaseLLM):
    """Judges with the same model the agents use (see shared/llm.py)."""

    def load_model(self):
        # DeepEvalBaseLLM.__init__ calls this and stores the result as self.model
        return get_llm(max_tokens=2048)

    def generate(self, prompt: str) -> str:
        return self.model.invoke(prompt).text

    async def a_generate(self, prompt: str) -> str:
        return (await self.model.ainvoke(prompt)).text

    def get_model_name(self):
        return MODEL_NAME