
from pathlib import Path


def load_documents():

    knowledge_folder = Path("knowledge")
    documents = {}

    for file_path in knowledge_folder.glob("*.txt"):

        content = file_path.read_text(encoding="utf-8")
        documents[file_path.name] = content

    return documents
