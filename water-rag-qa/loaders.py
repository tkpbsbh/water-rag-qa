import os
from pathlib import Path
from docx import Document

def load_txt(file_path):
    """加载 txt 文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def load_md(file_path):
    """加载 markdown 文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def load_docx(file_path):
    """加载 docx 文件"""
    doc = Document(file_path)
    return '\n'.join([para.text for para in doc.paragraphs])

def load_documents(docs_dir='documents'):
    """加载所有文档"""
    documents = []
    docs_path = Path(docs_dir)

    if not docs_path.exists():
        print(f"警告: {docs_dir} 目录不存在")
        return documents

    loaders = {
        '.txt': load_txt,
        '.md': load_md,
        '.docx': load_docx
    }

    for file_path in docs_path.iterdir():
        if file_path.is_file():
            ext = file_path.suffix.lower()
            if ext in loaders:
                try:
                    content = loaders[ext](str(file_path))
                    documents.append({
                        'content': content,
                        'source': file_path.name
                    })
                    print(f"已加载: {file_path.name}")
                except Exception as e:
                    print(f"加载失败 {file_path.name}: {e}")

    return documents

def split_text(text, chunk_size=300, overlap=50):
    """简单的文本分块"""
    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk)
        start = end - overlap

    return chunks
