from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict, Any

def create_splitter(chunk_size: int = 800, chunk_overlap: int = 150) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "; ", ", ", " ", ""],
        length_function=len
    )

def split_pdf_pages(
    pages: List[Dict[str, Any]],
    chunk_size: int = 800,
    chunk_overlap: int = 150
) -> List[Dict[str, Any]]:
    """
    Splits text page-by-page, attaching page number and chunk indices to every piece.
    """
    splitter = create_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    all_chunks = []
    global_index = 0

    for page in pages:
        page_num = page["page_number"]
        page_text = page["text"]

        splits = splitter.split_text(page_text)
        for chunk_text in splits:
            cleaned = chunk_text.strip()
            if len(cleaned) >= 20:  # Skip trivial fragments
                all_chunks.append({
                    "chunk_index": global_index,
                    "page_number": page_num,
                    "text": cleaned
                })
                global_index += 1

    return all_chunks

def split_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> List[str]:
    """
    Backward-compatible splitter returning List[str].
    """
    splitter = create_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return splitter.split_text(text)

def deduplicate_chunks(chunks: List[Dict[str, Any]], jaccard_threshold: float = 0.85) -> List[Dict[str, Any]]:
    """
    Filters out identical or near-duplicate passages using token-level Jaccard similarity.
    """
    unique_chunks = []
    seen_token_sets = []

    for chunk in chunks:
        tokens = set(chunk["text"].lower().split())
        if not tokens:
            continue

        is_duplicate = False
        for existing_set in seen_token_sets:
            intersection = len(tokens & existing_set)
            union = len(tokens | existing_set)
            similarity = intersection / union if union > 0 else 0

            if similarity >= jaccard_threshold:
                is_duplicate = True
                break

        if not is_duplicate:
            unique_chunks.append(chunk)
            seen_token_sets.append(tokens)

    return unique_chunks
