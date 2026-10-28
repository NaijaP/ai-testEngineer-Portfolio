import json
import xml.etree.ElementTree as ET
from pathlib import Path

from shared.llm import get_llm
from langchain_core.documents import Document
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from rag_pipeline.vectorstore import FaissVectorStore

APP_DIR = Path(__file__).parent
PATTERNS_FILE = APP_DIR / "data" / "flaky_patterns.json"


def _failures_in_file(xml_path: Path) -> list:
    tree = ET.parse(xml_path)
    failures = []
    for testcase in tree.getroot().iter("testcase"):
        failure = testcase.find("failure")
        if failure is None:
            failure = testcase.find("error")        # setup/teardown errors use <error>
        if failure is None:
            continue
        message = (failure.get("message") or failure.text or "").strip()
        message = message.split("Aria snapshot:")[0].strip()   # page content, not the error
        trace_lines = (failure.text or "").splitlines()
        failing_code = [
            line.strip() for line in trace_lines if line.startswith(">") or ".py:" in line
        ]
        failures.append(
            f"source_file={xml_path.name}\n"
            f"classname={testcase.get('classname')}\n"
            f"test={testcase.get('name')}\n"
            f"failure_type={failure.get('type') or 'n/a'}\n"
            f"message={message[:600]}\n"
            f"failing_line={' | '.join(failing_code)[:300]}"
        )
    return failures


@tool
def parse_failures_from_report(results_path: str) -> str:
    """Find every failed test case under a test-results path and return each one's source
    file, classname, test name, failure type, and message. results_path may be a single
    JUnit/Gradle XML file, or a directory - a real regression run writes one XML per test
    class there, so pass the directory to triage the whole run in one call."""
    path = Path(results_path)
    xml_files = [path] if path.is_file() else sorted(path.glob("**/*.xml"))
    failures = []
    for xml_file in xml_files:
        try:
            failures.extend(_failures_in_file(xml_file))
        except ET.ParseError:
            continue
    if not failures:
        return "No failures found under this path."
    return "\n\n---\n\n".join(failures)


with open(PATTERNS_FILE) as f:
    _pattern_records = json.load(f)

_pattern_documents = [
    Document(page_content=record["text"], metadata={"source": record["title"]})
    for record in _pattern_records
]

flaky_pattern_store = FaissVectorStore(
    persist_dir=str(APP_DIR / "flaky_patterns_store"),
    chunk_size=800,
    chunk_overlap=80,
)
flaky_pattern_store.build_from_documents(_pattern_documents)


@tool
def search_known_flaky_patterns(error_signature: str) -> str:
    """Search the knowledge base of known flaky-vs-real-bug failure signatures for the
    pattern that best matches a given failure's type/message. Call this once per failed
    test case."""
    retrieved = flaky_pattern_store.search(error_signature, top_k=2)
    return "\n\n".join(
        f"[{r['metadata'].get('source', 'unknown')}] {r['metadata'].get('text', '')}"
        for r in retrieved
        if r["metadata"]
    )


llm = get_llm(max_tokens=4096)
llm_with_tools = llm.bind_tools([parse_failures_from_report, search_known_flaky_patterns])


def call_model(state: MessagesState):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}


def should_continue(state: MessagesState):
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return END


_graph = StateGraph(MessagesState)
_graph.add_node("agent", call_model)
_graph.add_node("tools", ToolNode([parse_failures_from_report, search_known_flaky_patterns]))
_graph.add_edge(START, "agent")
_graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
_graph.add_edge("tools", "agent")

app = _graph.compile()
