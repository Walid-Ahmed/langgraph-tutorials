# rag_index.py: build a FAISS index from a folder of .txt files (Chapter 5, Listing 5.2).
# Shared by 5-Workflows and 6-Agents; build the index once, and graph nodes only call similarity_search.
# Needs OPENAI_API_KEY in .env for the embeddings. Imported, not run:
#   from rag_index import build_vectorstore

from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


def build_vectorstore(docs_dir: str | Path) -> FAISS:    # str | Path: a plain string or a Path both work
    """Load, split, and embed every .txt file in docs_dir into a FAISS index."""
    loader = DirectoryLoader(str(docs_dir), glob="**/*.txt",
                             loader_cls=TextLoader, loader_kwargs={"encoding": "utf-8"})
    raw_docs = loader.load()

    # Overlap keeps a sentence that straddles a boundary findable from either chunk.
    splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
    chunks = splitter.split_documents(raw_docs)

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    return FAISS.from_documents(chunks, embeddings)       # embed every chunk, once
