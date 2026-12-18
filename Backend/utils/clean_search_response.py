def clean_chunks(documents):

    return [
        {
            "content": c["content"],
            "file_path": c["file_path"],
            "file_name": c["file_name"],
            "language": c["language"],
            "chunk_id": c.get("chunk_id"),
            "chunk_type": c.get("chunk_type"),
            "chunk_name": c.get("chunk_name"),
            "parent_name": c.get("parent_name"),
            "start_line": c.get("start_line"),
            "end_line": c.get("end_line"),
            "score": c.get("score", 0)
        }
        for c in documents
    ]