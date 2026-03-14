CHUNK, OVERLAP = 1600, 200  # ~400 tokens, ~50 token overlap


def chunk_files(files):
    chunks = []
    for f in files:
        content, i, idx = f["content"], 0, 0
        while i < len(content):
            chunks.append({
                "path": f["path"],
                "chunk": content[i : i + CHUNK],
                "chunk_id": f"{f['path']}::chunk_{idx}",
            })
            i += CHUNK - OVERLAP
            idx += 1
    return chunks
