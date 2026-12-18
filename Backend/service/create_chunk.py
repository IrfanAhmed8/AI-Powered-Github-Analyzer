
import os
import ast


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

    def create_chunk(
        content,
        file_name,
        file_path,
        language,
        chunk_type,
        chunk_name,
        parent_name,
        start_line,
        end_line
    ):

        if not content.strip():
            return None

        return {
            "content": content,
            "file_name": file_name,
            "file_path": file_path,
            "language": language,
            "document_type": "source_file",
            "chunk_type": chunk_type,
            "chunk_name": chunk_name,
            "parent_name": parent_name,
            "start_line": start_line,
            "end_line": end_line
        }

    def split_python_file(
        content,
        file_name,
        file_path,
        language
    ):

        chunks = []

        try:
            tree = ast.parse(content)
        except SyntaxError:
            # Fallback if the Python file cannot be parsed
            return split_text_file(
                content,
                file_name,
                file_path,
                language
            )

        lines = content.splitlines()

        def get_source(node):
            start = node.lineno
            end = node.end_lineno

            return "\n".join(lines[start - 1:end])

        # Collect top-level definitions and their source ranges.
        top_level_nodes = [
            node for node in tree.body
            if isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef
                )
            )
        ]

        # Preserve imports, constants and other module-level code.
        module_ranges = []
        cursor = 1

        for node in top_level_nodes:

            if cursor < node.lineno:
                module_ranges.append(
                    (cursor, node.lineno - 1)
                )

            cursor = node.end_lineno + 1

        if cursor <= len(lines):
            module_ranges.append(
                (cursor, len(lines))
            )

        for start, end in module_ranges:

            module_content = "\n".join(
                lines[start - 1:end]
            )

            chunk = create_chunk(
                module_content,
                file_name,
                file_path,
                language,
                "module",
                "module_level_code",
                None,
                start,
                end
            )

            if chunk:
                chunks.append(chunk)

        # Extract top-level functions and classes.
        for node in top_level_nodes:

            if isinstance(node, ast.ClassDef):

                class_name = node.name

                chunk = create_chunk(
                    get_source(node),
                    file_name,
                    file_path,
                    language,
                    "class",
                    class_name,
                    None,
                    node.lineno,
                    node.end_lineno
                )

                if chunk:
                    chunks.append(chunk)

                # Extract methods separately as well.
                for child in node.body:

                    if isinstance(
                        child,
                        (
                            ast.FunctionDef,
                            ast.AsyncFunctionDef
                        )
                    ):

                        method_chunk = create_chunk(
                            get_source(child),
                            file_name,
                            file_path,
                            language,
                            "method",
                            child.name,
                            class_name,
                            child.lineno,
                            child.end_lineno
                        )

                        if method_chunk:
                            chunks.append(method_chunk)

            else:

                function_chunk = create_chunk(
                    get_source(node),
                    file_name,
                    file_path,
                    language,
                    "function",
                    node.name,
                    None,
                    node.lineno,
                    node.end_lineno
                )

                if function_chunk:
                    chunks.append(function_chunk)

        return chunks

    def split_text_file(
        content,
        file_name,
        file_path,
        language,
        max_lines=80
    ):

        chunks = []
        lines = content.splitlines()

        for start in range(0, len(lines), max_lines):

            end = min(start + max_lines, len(lines))

            chunk_content = "\n".join(
                lines[start:end]
            )

            chunk = create_chunk(
                chunk_content,
                file_name,
                file_path,
                language,
                "section",
                f"section_{start // max_lines + 1}",
                None,
                start + 1,
                end
            )

            if chunk:
                chunks.append(chunk)

        return chunks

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
            ).replace("\\", "/")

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

            if ext == ".py":

                file_chunks = split_python_file(
                    content,
                    file,
                    relative_path,
                    ext
                )

            else:

                file_chunks = split_text_file(
                    content,
                    file,
                    relative_path,
                    ext
                )

            documents.extend(file_chunks)

    print("--------------------------------")
    print("DOCUMENT CHUNKING COMPLETED")
    print(f"Total chunks: {len(documents)}")
    print("--------------------------------")

    return documents
