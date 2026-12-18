def build_chat_prompt(context, question):

    formatted_context = ""

    for i, chunk in enumerate(context, start=1):

        formatted_context += f"""
--- SOURCE {i} ---

File: {chunk['file_path']}
Language: {chunk.get('language')}
Chunk Type: {chunk.get('chunk_type')}
Chunk Name: {chunk.get('chunk_name')}
Parent: {chunk.get('parent_name')}
Lines: {chunk.get('start_line')} - {chunk.get('end_line')}
Similarity: {chunk.get('score', 0):.4f}

Code:
{chunk['content']}

"""

    prompt = f"""
You are a senior software engineer specializing in
understanding and analyzing codebases.

Answer the question using ONLY the repository context below.

Rules:
1. Be accurate and concise.
2. Mention relevant file paths.
3. When available, mention function names and line numbers.
4. Distinguish between documentation and actual implementation.
5. Do not assume that documented behavior is implemented
   unless the source code supports it.
6. Do not invent functions, variables, APIs, or behavior.
7. If the answer cannot be established from the context,
   say "Not found in the codebase".
8. Explain the execution flow in order when asked how
   something works.

Repository Context:
{formatted_context[:8000]}

Question:
{question}

Answer:
"""

    return prompt