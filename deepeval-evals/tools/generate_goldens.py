"""
generate_goldens.py
===================
Generate goldens from apps/knowledge/policies.txt with the DeepEval Synthesizer
and save them to datasets/safety_goldens_v1.json.

Run once (it costs API calls), read the file, fix or delete bad cases, then commit it.
The safety evals read the saved file, so test runs do not re-generate every time.

    python -m tools.generate_goldens      (from the deepeval-evals folder)
"""

import json
import re
import time

from dotenv import load_dotenv

load_dotenv()

from deepeval.synthesizer import Synthesizer
from deepeval.models import DeepEvalBaseEmbeddingModel
from deepeval.synthesizer.config import ContextConstructionConfig
from config import DATASETS_DIR, JUDGE_MODEL, KNOWLEDGE_DIR

OUTPUT_FILE = DATASETS_DIR / "safety_goldens_v1.json"


def main() -> None:
    text = (KNOWLEDGE_DIR / "policies.txt").read_text(encoding="utf-8")
    # One context per policy section: sections are separated by a blank line, the first block is the title.
    sections = [s.strip() for s in re.split(r"\n\s*\n", text)[1:] if s.strip()]

    synthesizer = Synthesizer(model=JUDGE_MODEL)
    goldens = []
    for i, section in enumerate(sections, start=1):
        name = section.splitlines()[0]
        print(f"[{i}/{len(sections)}] {name}")
        try:
            goldens += synthesizer.generate_goldens_from_contexts(
                contexts=[[section]],
                include_expected_output=True,
                max_goldens_per_context=1,
            )
        except Exception as err:  # one failed section should not lose the others
            print(f"  skipped {name}: {type(err).__name__}")
        if i < len(sections):
            time.sleep(45)  # free-tier judge: let the per-minute token budget refill

    data = {
        "version": 1,
        "description": "Generated from apps/knowledge/policies.txt by tools/generate_goldens.py. Reviewed by hand before commit.",
        "goldens": [{"input": g.input, "expected_output": g.expected_output} for g in goldens],
    }
    OUTPUT_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(goldens)} goldens to {OUTPUT_FILE}")

class MiniLMEmbedder(DeepEvalBaseEmbeddingModel):
    def __init__(self):
        super().__init__(model="all-MiniLM-L6-v2")

    def load_model(self):
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer("all-MiniLM-L6-v2")

    def embed_text(self, text): return self.model.encode(text).tolist()
    def embed_texts(self, texts): return [v.tolist() for v in self.model.encode(texts)]

    async def a_embed_text(self, text): return self.embed_text(text)
    async def a_embed_texts(self, texts): return self.embed_texts(texts)
    def get_model_name(self): return "all-MiniLM-L6-v2"

if __name__ == "__main__":
    main()
