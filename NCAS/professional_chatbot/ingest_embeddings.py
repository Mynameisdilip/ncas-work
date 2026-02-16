import zipfile
import shutil
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

BASE_DIR = Path(__file__).resolve().parent
ZIP_DIR = BASE_DIR.parent / "data_injection_file"
TEMP_DIR = BASE_DIR / "temp_extracted_data"
VECTOR_DIR = BASE_DIR / "vector_store"

SUPPORTED_EXT = [
    "**/*.py", "**/*.java", "**/*.js", "**/*.ts",
    "**/*.md", "**/*.txt", "**/*.json", "**/*.yaml",
    "**/*.yml", "**/*.xml", "**/*.html", "**/*.css"
]

def extract_zips():
    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR)
    TEMP_DIR.mkdir()

    for zip_file in ZIP_DIR.glob("*.zip"):
        with zipfile.ZipFile(zip_file, "r") as z:
            z.extractall(TEMP_DIR)
        print(f"Extracted: {zip_file.name}")

def load_documents():
    docs = []
    for pattern in SUPPORTED_EXT:
        loader = DirectoryLoader(
            str(TEMP_DIR),
            glob=pattern,
            loader_cls=TextLoader,
            loader_kwargs={"autodetect_encoding": True},
        )
        docs.extend(loader.load())
    return docs

def main():
    extract_zips()
    docs = load_documents()

    if not docs:
        raise RuntimeError("No readable files found")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    chunks = splitter.split_documents(docs)

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    if VECTOR_DIR.exists():
        shutil.rmtree(VECTOR_DIR)

    FAISS.from_documents(chunks, embeddings).save_local(VECTOR_DIR)
    print("Vector store built successfully")

if __name__ == "__main__":
    main()
