import json
from pathlib import Path
from typing import List, Any
from langchain_core.documents import Document


def load_all_documents(data_dir: str) -> List[Any]:
    """
    Load every JSON knowledge file under data_dir into langchain Document objects.
    Expected schema per file: a list of {"title": ..., "text": ...} records.
    """
    data_path = Path(data_dir).resolve()
    print(f"[DEBUG] data_path: {data_path}")
    documents = []

    json_files = list(data_path.glob("**/*.json"))
    print(f"[DEBUG] Found {len(json_files)} JSON files: {[str(f) for f in json_files]}")
    for json_file in json_files:
        print(f"[DEBUG] Loading JSON file: {json_file}")
        try:
            with open(json_file, "r") as f:
                records = json.load(f)
            for record in records:
                title = record.get("title", "")
                text = record.get("text", "")
                documents.append(Document(
                    page_content=f"{title}: {text}",
                    metadata={"source_file": json_file.name, "source": title},
                ))
            print(f"[DEBUG] Loaded {len(records)} records from: {json_file}")
        except Exception as e:
            print(f"[ERROR] Failed to load {json_file}: {e}")

    print(f"[DEBUG] Total documents loaded: {len(documents)}")
    return documents
