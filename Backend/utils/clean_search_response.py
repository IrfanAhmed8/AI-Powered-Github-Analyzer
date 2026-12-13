
def clean_chunks(documents):

    return [
        {
            "content": c["content"],
            "file_path": c["file_path"],
            "file_name": c["file_name"],
            "language": c["language"],
            "score": c.get("score", 0)
        }
        for c in documents
    ]
