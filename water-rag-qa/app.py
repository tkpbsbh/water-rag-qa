"""
app.py
基于 RAG 的水利领域智能问答系统 - Streamlit 主界面
运行方式: streamlit run app.py
"""

import streamlit as st
import os
from rag_pipeline import RAGPipeline

# ===== 页面基础配置 =====
st.set_page_config(
    page_title="水利智能问答系统（RAG）",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ===== 自定义 CSS 样式 =====
st.markdown("""
<style>
.rag-step {
    background-color: #f0f8ff;
    border-left: 4px solid #1890ff;
    padding: 10px 14px;
    margin: 8px 0;
    border-radius: 4px;
}
.source-tag {
    background-color: #e6f7ff;
    color: #096dd9;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 0.85em;
    font-weight: bold;
}
.score-tag {
    background-color: #f6ffed;
    color: #389e0d;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 0.85em;
}
</style>
""", unsafe_allow_html=True)

# ===== 标题 =====
st.title("💧 水利领域智能问答系统")
st.caption("基于检索增强生成（RAG）技术 | 知识库：水利领域专业文档")
st.markdown("---")

# ===== 侧边栏 =====
with st.sidebar:
    st.header("🔄 RAG 技术流程")

    st.markdown("""
    <div class="rag-step">
    <b>① 检索（Retrieve）</b><br>
    将用户问题向量化，从本地知识库中检索最相关的文本片段（Top-K）
    </div>

    <div class="rag-step">
    <b>② 增强（Augment）</b><br>
    将检索到的知识片段拼接到 Prompt 中，作为大模型的上下文信息
    </div>

    <div class="rag-step">
    <b>③ 生成（Generate）</b><br>
    大模型基于上下文知识，针对用户问题生成专业、准确的回答
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**知识库文档**")

    # 显示已有文档列表
    docs_dir = "documents"
    if os.path.exists(docs_dir):
        files = [f for f in os.listdir(docs_dir)
                 if f.endswith(('.txt', '.md', '.docx'))]
        for f in files:
            st.markdown(f"📄 {f}")
    else:
        st.warning("documents/ 目录不存在")

    st.markdown("---")

    # 检索参数设置
    st.markdown("**检索参数**")
    top_k = st.slider("返回片段数量（Top-K）", min_value=1, max_value=5, value=3)

    # 检查索引是否存在（同时检查 index.faiss 和 metadata.json）
    index_exists = (
        os.path.exists("vector_store/index.faiss") and
        os.path.exists("vector_store/metadata.json")
    )
    if index_exists:
        st.success("✅ 向量索引已就绪")
    else:
        st.error("❌ 向量索引未构建，请先运行 build_index.py")

# ===== 加载 RAG 系统（只加载一次） =====
@st.cache_resource
def load_rag():
    """加载 RAG 系统（含向量索引和 Embedding 模型）"""
    return RAGPipeline()

# 初始化检查
rag_ready = (
    os.path.exists("vector_store/index.faiss") and
    os.path.exists("vector_store/metadata.json")
)

if not rag_ready:
    st.error("⚠️ 向量索引不存在！请先在终端运行：`python build_index.py`")
    st.stop()

try:
    rag = load_rag()
except ValueError as e:
    # 捕获环境变量配置错误
    st.error(f"⚠️ 配置错误\n\n{str(e)}")
    st.stop()
except Exception as e:
    st.error(f"系统初始化失败: {e}")
    st.stop()

# ===== 主界面 =====
col_main, col_info = st.columns([3, 1])

# 示例问题按钮写入 session_state，text_input 读取它作为默认值
with col_info:
    st.markdown("**示例问题**")
    example_questions = [
        "什么是防洪标准？",
        "水库调度的主要原则",
        "河道治理有哪些措施？",
        "如何保护水资源？",
        "水土流失的危害是什么？"
    ]
    for eq in example_questions:
        if st.button(eq, key=f"btn_{eq}"):
            st.session_state["question_input"] = eq

with col_main:
    question = st.text_input(
        "🔍 请输入您的水利问题",
        placeholder="例如：什么是防洪标准？水库调度的主要原则是什么？",
        key="question_input",
    )
    submit = st.button("🚀 提交问题", type="primary", use_container_width=False)

# ===== 执行查询 =====
if submit and question.strip():
    with st.spinner("⏳ 正在检索知识库并生成回答..."):
        result = rag.query(question, top_k=top_k)

    # ===== 显示用户问题 =====
    st.markdown("---")
    st.markdown(f"### ❓ 用户问题\n> {question}")

    # ===== 显示 RAG 检索结果（核心展示区） =====
    st.markdown("---")
    st.markdown("### 📚 第一步：检索到的相关知识片段")

    if result['retrieved_docs']:
        st.caption(f"从知识库中检索出 {len(result['retrieved_docs'])} 个相关文本片段")

        for i, doc in enumerate(result['retrieved_docs'], 1):
            # 得分越低越相似（L2距离）
            score = doc['score']
            # 注意：这里的"相关度"是基于L2距离的演示型指标，用于可视化展示
            # 计算公式：relevance = 1 - distance/(distance+1)，将距离映射到0-1区间
            # 这不是严格的概率相似度，仅用于答辩演示时的直观展示
            relevance = max(0.0, 1.0 - score / (score + 1.0))

            with st.expander(
                f"片段 {i}  |  来源: {doc['source']}  |  相关度: {relevance:.2%}  |  L2 距离: {score:.4f}",
                expanded=True
            ):
                st.markdown(f"""
<span class="source-tag">📄 {doc['source']}</span>
&nbsp;&nbsp;
<span class="score-tag">相关度 {relevance:.2%}</span>
""", unsafe_allow_html=True)
                st.markdown("")
                st.text(doc['content'].strip())
    else:
        st.warning("⚠️ 知识库中未检索到足够相关信息")
        st.info("💡 可能原因：\n- 问题不属于水利领域\n- 知识库中缺少相关内容\n- 问题表述与文档用词差异较大")

    # ===== 显示 Prompt 增强说明 =====
    if result['retrieved_docs']:
        st.markdown("---")
        st.markdown("### 🔗 第二步：增强 Prompt")
        st.caption("将检索片段拼接至 Prompt，一起发送给大模型")

        with st.expander("查看 Prompt 结构（展开）"):
            st.markdown("**系统提示词：**")
            st.code("你是一个专业的水利领域问答助手，擅长基于提供的知识库内容回答问题。", language="text")

            st.markdown("**用户 Prompt 结构：**")
            context_preview = "\n\n".join([
                f"[来源: {doc['source']}]\n{doc['content'][:80]}..."
                for doc in result['retrieved_docs']
            ])
            prompt_preview = f"""知识库内容：
{context_preview}

用户问题：{question}

请基于上述知识库内容回答问题。"""
            st.code(prompt_preview, language="text")

    # ===== 显示最终答案 =====
    st.markdown("---")
    st.markdown("### 💡 第三步：大模型生成的回答")
    if result['retrieved_docs']:
        st.success(result['answer'])
    else:
        st.error(result['answer'])

elif submit and not question.strip():
    st.warning("请输入问题后再提交。")
