import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_engine import rag_engine
import re

def read_textbook_content():
    """Read textbook content from the docs directory"""
    textbook_dir = "../physical-ai-textbook/docs"
    content_chunks = []
    
    # Read intro.md
    intro_path = os.path.join(textbook_dir, "intro.md")
    if os.path.exists(intro_path):
        with open(intro_path, "r", encoding="utf-8") as f:
            content = f.read()
            # Split into chunks of approximately 1000 characters
            chunks = split_text_into_chunks(content, 1000)
            for i, chunk in enumerate(chunks):
                content_chunks.append({
                    "id": f"intro_{i}",
                    "content": chunk,
                    "source": "Introduction"
                })
    
    # Read chapter files
    chapters_dir = os.path.join(textbook_dir, "chapters")
    if os.path.exists(chapters_dir):
        for filename in os.listdir(chapters_dir):
            if filename.endswith(".md"):
                file_path = os.path.join(chapters_dir, filename)
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    # Split into chunks
                    chunks = split_text_into_chunks(content, 1000)
                    for i, chunk in enumerate(chunks):
                        content_chunks.append({
                            "id": f"{filename}_{i}",
                            "content": chunk,
                            "source": filename.replace(".md", "")
                        })
    
    return content_chunks

def split_text_into_chunks(text, chunk_size):
    """Split text into chunks of approximately chunk_size characters"""
    # Remove frontmatter (--- ... ---)
    text = re.sub(r'^---.*?---\s*', '', text, flags=re.DOTALL)
    
    # Split by sections first
    sections = re.split(r'(##+ .+)', text)
    
    chunks = []
    current_chunk = ""
    
    for section in sections:
        if len(current_chunk) + len(section) > chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = section
        else:
            current_chunk += section
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    # Further split any remaining large chunks
    final_chunks = []
    for chunk in chunks:
        if len(chunk) > chunk_size:
            # Split by sentences
            sentences = re.split(r'(?<=[.!?])\s+', chunk)
            sub_chunk = ""
            for sentence in sentences:
                if len(sub_chunk) + len(sentence) > chunk_size and sub_chunk:
                    final_chunks.append(sub_chunk.strip())
                    sub_chunk = sentence
                else:
                    sub_chunk += " " + sentence if sub_chunk else sentence
            if sub_chunk:
                final_chunks.append(sub_chunk.strip())
        else:
            final_chunks.append(chunk)
    
    return final_chunks

def index_textbook():
    """Index all textbook content into Qdrant"""
    print("Reading textbook content...")
    content_chunks = read_textbook_content()
    
    print(f"Found {len(content_chunks)} content chunks to index")
    
    # Index each chunk
    for i, chunk in enumerate(content_chunks):
        print(f"Indexing chunk {i+1}/{len(content_chunks)}: {chunk['id']}")
        try:
            rag_engine.index_document(
                doc_id=chunk["id"],
                content=chunk["content"],
                metadata={"source": chunk["source"]}
            )
        except Exception as e:
            print(f"Error indexing chunk {chunk['id']}: {e}")
    
    print("Indexing complete!")

if __name__ == "__main__":
    index_textbook()