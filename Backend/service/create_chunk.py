
import os

def create_file_documents(repo_path):

    documents = []

    VALID_EXTENSIONS = {
        ".py", ".js", ".java", ".jsx",
        ".cpp", ".c", ".rb", ".go",
        ".ts", ".md", ".css", ".html"
    }

    IGNORE_DIRS = {
        ".git",
        "node_modules",
        "venv",
        "__pycache__",
        ".venv"
    }

    IGNORE_FILES = {
        "package-lock.json",
    }

    for root, dirs, files in os.walk(repo_path):

        dirs[:] = [
            d for d in dirs
            if d not in IGNORE_DIRS
        ]

        for file in files:

            if file in IGNORE_FILES:
                continue

            ext = os.path.splitext(file)[1].lower()

            if ext not in VALID_EXTENSIONS:
                continue

            file_path = os.path.join(root, file)

            relative_path = os.path.relpath(
                file_path,
                repo_path
            )

            try:
                with open(
                    file_path,
                    "r",
                    encoding="utf-8",
                    errors="ignore"
                ) as f:

                    content = f.read()

            except Exception as e:
                print(f"Skipping {relative_path}: {e}")
                continue

            if not content.strip():
                continue

            document = {
                "content": content,
                "file_name": file,
                "file_path": relative_path,
                "language": ext,
                "document_type": "source_file"
            }

            documents.append(document)

    return documents
