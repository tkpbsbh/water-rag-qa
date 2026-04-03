"""
build_index.py
构建向量索引，将文档切分后向量化存入 FAISS
运行方法: python build_index.py
"""

import os
import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from loaders import load_documents, split_text

VECTOR_STORE_DIR = 'vector_store'
DOCS_DIR = 'documents'
CHUNK_SIZE = 300
OVERLAP = 50

def build_index():
    print("=== 开始构建向量索引 ===\n")

    # 1. 加载文档
    print("步骤 1/4: 加载文档...")
    documents = load_documents(DOCS_DIR)
    if not documents:
        print("错误: 未找到任何文档，请确认 documents/ 目录中有 .txt/.md/.docx 文件")
        return

    # 2. 文本切分
    print("\n步骤 2/4: 切分文本...")
    all_chunks = []
    all_metadata = []
    for doc in documents:
        chunks = split_text(doc['content'], CHUNK_SIZE, OVERLAP)
        for chunk in chunks:
            all_chunks.append(chunk)
            all_metadata.append({'source': doc['source']})
    print(f"  共切分出 {len(all_chunks)} 个文本块")

    # 3. 向量化
    print("\n步骤 3/4: 向量化（首次运行会下载模型，需等待）...")
    model = SentenceTransformer('BAAI/bge-small-zh-v1.5')
    vectors = model.encode(all_chunks, show_progress_bar=True)
    vectors = np.array(vectors, dtype='float32')
    print(f"  向量维度: {vectors.shape}")

    # 4. 存储索引
    print("\n步骤 4/4: 构建并保存 FAISS 索引...")
    os.makedirs(VECTOR_STORE_DIR, exist_ok=True)

    dimension = vectors.shape[1]
    index = faiss.IndexFlatL2(dimension)  # L2 距离（值越小越相似）
    index.add(vectors)

    faiss.write_index(index, os.path.join(VECTOR_STORE_DIR, 'index.faiss'))

    with open(os.path.join(VECTOR_STORE_DIR, 'metadata.json'), 'w', encoding='utf-8') as f:
        json.dump({'chunks': all_chunks, 'metadata': all_metadata}, f, ensure_ascii=False, indent=2)

    print(f"\n=== 索引构建完成 ===")
    print(f"  已保存到: {VECTOR_STORE_DIR}/")
    print(f"  共索引 {len(all_chunks)} 个文本块，来自 {len(documents)} 份文档")
    print(f"\n现在可以运行: streamlit run app.py")

if __name__ == '__main__':
    build_index()
