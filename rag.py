
import os
from pathlib import Path

from dotenv import load_dotenv

from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
)

load_dotenv()

UPLOAD_DIR = "uploads"
CHROMA_DIR = "chroma_db"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CHROMA_DIR, exist_ok=True)


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )


def get_vector_store():
    return Chroma(
        collection_name="pranathibot_documents",
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )


def load_document(file_path: str):

    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        loader = PyPDFLoader(file_path)

    elif extension == ".docx":
        loader = Docx2txtLoader(file_path)

    elif extension in [".txt", ".md"]:
        loader = TextLoader(file_path, encoding="utf-8")

    else:
        raise ValueError("Unsupported file format")

    return loader.load()


def add_document(file_path: str, thread_id: str):

    documents = load_document(file_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    chunks = splitter.split_documents(documents)

    for chunk in chunks:
        chunk.metadata["thread_id"] = thread_id
        chunk.metadata["source"] = os.path.basename(file_path)

    vector_store = get_vector_store()
    vector_store.add_documents(chunks)

    return len(chunks)


def search_documents(thread_id: str, question: str):

    vector_store = get_vector_store()

    results = vector_store.similarity_search(
        question,
        k=4,
        filter={"thread_id": thread_id},
    )

    return [
        result.page_content
        for result in results
    ]
