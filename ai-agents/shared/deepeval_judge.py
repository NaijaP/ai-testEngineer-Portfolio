"""The LLM judge used by every DeepEval eval in this repo.

DeepEval defaults to OpenAI for its judged metrics. Wrapping Claude in a DeepEvalBaseLLM
means one API key covers both roles - the agent under test and the judge grading it - so
there is no second provider to configure in CI.

Worth stating the trade-off out loud, because it's a fair interview question: the judge and
the agent are the same model family, so a shared blind spot would go unnoticed. That is
acceptable here because the judged metrics grade against an expected_output or an explicit
criteria rather than asking the judge to solve the task itself. Swapping in a different
provider for the judge is a one-line change.
"""
# NOTE: the import lines (13-14) were collapsed in the editor screenshot ("import ...").
# These two are inferred from the names the file uses - check them against your original.
from deepeval.models import DeepEvalBaseLLM
from langchain_anthropic import ChatAnthropic

DEFAULT_JUDGE_MODEL = "claude-sonnet-4-5-20250929"


class AnthropicJudge(DeepEvalBaseLLM):
    """Judges with the same Claude model the agents themselves use."""

    def __init__(self, model: str = DEFAULT_JUDGE_MODEL):
        self.model = model

    def load_model(self):
        return ChatAnthropic(model=self.model, max_tokens=1024)

    def generate(self, prompt: str) -> str:
        return self.load_model().invoke(prompt).content

    async def a_generate(self, prompt: str) -> str:
        response = await self.load_model().ainvoke(prompt)
        return response.content

    def get_model_name(self):
        return self.model
