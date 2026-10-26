import json
from pathlib import Path
from typing import TypedDict

from langchain_anthropic import ChatAnthropic
# from langchain_openai import ChatOpenAI  # swap-in once using an OpenAI key
from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph

from rag_pipeline.vectorstore import FaissVectorStore

APP_DIR = Path(__file__).parent
RUNBOOKS_FILE = APP_DIR / "data" / "runbooks.json"


class GraphState(TypedDict):
    query: str
    retrieved: list
    answer: str


with open(RUNBOOKS_FILE) as f:
    _runbook_records = json.load(f)

_runbook_documents = [
    Document(page_content=record["text"], metadata={"source": record["title"]})
    for record in _runbook_records
]

runbook_store = FaissVectorStore(
    persist_dir=str(APP_DIR / "runbooks_store"),
    chunk_size=220,
    chunk_overlap=30,
)
runbook_store.build_from_documents(_runbook_documents)


def _calibrate_no_match_distance(store: FaissVectorStore, margin: float = 1.5) -> float:
    """The right 'no real match' cutoff depends on the embedding model's raw L2 distance
    scale, so a hardcoded constant isn't portable. Derive it from the corpus instead: query
    with each stored chunk's own text (always its own nearest neighbor, distance ~0) and
    look at the *second*-nearest hit - that's how far apart the two closest-but-still-
    different chunks in the knowledge base are. The worst (max) such distance, times a
    safety margin, becomes the cutoff: a query farther than that from its best match is
    further from the knowledge base than any two genuinely related chunks are from each
    other, i.e. off-topic."""
    worst = 0.0
    for chunk in store.metadata:
        neighbors = store.search(chunk["text"], top_k=2)
        if len(neighbors) > 1 and neighbors[1]["metadata"]:
            worst = max(worst, neighbors[1]["distance"])
    return worst * margin


NO_MATCH_DISTANCE = _calibrate_no_match_distance(runbook_store)

llm = ChatAnthropic(model="claude-sonnet-4-5-20250929")
# llm = ChatOpenAI(model="gpt-4o")  # swap-in once using an OpenAI key


def retrieve(state: GraphState) -> dict:
    results = runbook_store.search(state["query"], top_k=2)
    matches = [r for r in results if r["metadata"] and r["distance"] <= NO_MATCH_DISTANCE]
    return {"retrieved": matches}


def has_matches(state: GraphState) -> str:
    return "generate" if state["retrieved"] else "no_match"


def no_match(state: GraphState) -> dict:
    return {"answer": "No runbook covers this issue - flag for manual investigation."}


def generate(state: GraphState) -> dict:
    context = "\n\n".join(
        f"[{r['metadata']['source']}] {r['metadata']['text']}" for r in state["retrieved"]
    )
    prompt = (
        "Using ONLY the runbook excerpts below, give a short root-cause diagnosis and fix "
        "for the user's issue. If the excerpts don't cover it, say so instead of guessing.\n\n"
        f"Runbook excerpts:\n{context}\n\n"
        f"User issue: {state['query']}"
    )
    response = llm.invoke(prompt)
    return {"answer": response.content}


_graph = StateGraph(GraphState)
_graph.add_node("retrieve", retrieve)
_graph.add_node("generate", generate)
_graph.add_node("no_match", no_match)
_graph.add_edge(START, "retrieve")
_graph.add_conditional_edges(
    "retrieve", has_matches, {"generate": "generate", "no_match": "no_match"}
)
_graph.add_edge("generate", END)
_graph.add_edge("no_match", END)

app = _graph.compile()
