import os
import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class RAGPipeline:
    def __init__(self, vector_store_dir='vector_store', relevance_threshold=25.0):
        """
        初始化 RAG 管道

        Args:
            vector_store_dir: 向量索引存储目录
            relevance_threshold: 相关性阈值（L2距离），超过此值认为不相关
                               默认25.0是基于BGE-small-zh模型在512维空间的经验值
                               - 距离 < 15: 高度相关
                               - 距离 15-25: 中等相关
                               - 距离 > 25: 不相关
        """
        self.vector_store_dir = vector_store_dir
        self.relevance_threshold = relevance_threshold
        self.embedding_model = SentenceTransformer('BAAI/bge-small-zh-v1.5')
        self.index = None
        self.chunks = []
        self.metadata = []

        # 校验环境变量配置
        self._validate_env_config()

        # 初始化 OpenAI 客户端
        self.client = OpenAI(
            api_key=os.getenv('OPENAI_API_KEY'),
            base_url=os.getenv('OPENAI_API_BASE')
        )
        self.model_name = os.getenv('MODEL_NAME', 'gpt-3.5-turbo')

        self.load_index()

    def _validate_env_config(self):
        """校验环境变量配置是否完整"""
        api_key = os.getenv('OPENAI_API_KEY')
        api_base = os.getenv('OPENAI_API_BASE')

        if not api_key or api_key == 'your_api_key_here':
            raise ValueError(
                "❌ 环境变量配置错误：OPENAI_API_KEY 未设置或为默认值\n"
                "请编辑 .env 文件，填入有效的 API Key"
            )

        if not api_base:
            raise ValueError(
                "❌ 环境变量配置错误：OPENAI_API_BASE 未设置\n"
                "请编辑 .env 文件，填入 API 地址（如 https://api.openai.com/v1）"
            )

    def load_index(self):
        """加载向量索引"""
        index_path = os.path.join(self.vector_store_dir, 'index.faiss')
        metadata_path = os.path.join(self.vector_store_dir, 'metadata.json')

        if os.path.exists(index_path) and os.path.exists(metadata_path):
            self.index = faiss.read_index(index_path)
            with open(metadata_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.chunks = data['chunks']
                self.metadata = data['metadata']
            print(f"已加载索引，共 {len(self.chunks)} 个文本块")
        else:
            print("未找到索引文件，请先运行 build_index.py")

    def retrieve(self, query, top_k=3):
        """
        检索相关文本块，并过滤掉不相关的结果

        Returns:
            list: 相关文本块列表，如果所有结果都不相关则返回空列表
        """
        if self.index is None:
            return []

        # 对查询进行向量化（FAISS 要求 float32）
        query_vector = self.embedding_model.encode([query], convert_to_numpy=True).astype('float32')

        # 搜索最相似的文本块
        distances, indices = self.index.search(query_vector, top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            distance = float(distances[0][i])

            # 应用相关性阈值过滤
            if distance > self.relevance_threshold:
                continue

            if idx < len(self.chunks):
                results.append({
                    'content': self.chunks[idx],
                    'source': self.metadata[idx]['source'],
                    'score': distance
                })

        return results

    def generate_answer(self, query, retrieved_docs):
        """基于检索结果生成答案"""
        if not retrieved_docs:
            return "抱歉，知识库中未检索到足够相关的信息，无法可靠回答该问题。建议您：\n1. 换一种方式描述问题\n2. 确认问题是否属于水利领域\n3. 联系管理员补充相关知识库内容"

        # 构建上下文
        context = "\n\n".join([
            f"[来源: {doc['source']}]\n{doc['content']}"
            for doc in retrieved_docs
        ])

        # 构建 prompt
        prompt = f"""你是一个水利领域的专业问答助手。请根据以下知识库内容回答用户问题。

知识库内容：
{context}

用户问题：{query}

请基于上述知识库内容回答问题。如果知识库内容不足以回答问题，请明确说明。回答要专业、准确、简洁。"""

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一个专业的水利领域问答助手，擅长基于提供的知识库内容回答问题。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"生成答案时出错: {str(e)}\n请检查网络连接和 API 配置是否正确。"

    def query(self, question, top_k=3):
        """完整的 RAG 查询流程"""
        # 步骤1: 检索
        retrieved_docs = self.retrieve(question, top_k)

        # 步骤2: 生成答案
        answer = self.generate_answer(question, retrieved_docs)

        return {
            'question': question,
            'retrieved_docs': retrieved_docs,
            'answer': answer
        }
