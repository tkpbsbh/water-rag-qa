# 快速启动指南

## 第一步：安装依赖

```bash
cd water-rag-qa
pip install -r requirements.txt
```

注意：首次运行会自动下载 BGE 中文 Embedding 模型（约 100MB），需要等待几分钟。

## 第二步：配置 API

**Windows 系统：**
```cmd
copy .env.example .env
notepad .env
```

**Linux/Mac 系统：**
```bash
cp .env.example .env
nano .env
```

编辑 `.env` 文件，填入你的 OpenAI API 配置：

```
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx
OPENAI_API_BASE=https://api.openai.com/v1
MODEL_NAME=gpt-3.5-turbo
```

⚠️ **重要**：必须填入有效的 API Key，不能保留默认值 `your_api_key_here`

如果使用其他兼容 OpenAI 的服务（如 Azure、国内代理等），修改 `OPENAI_API_BASE` 即可。

## 第三步：构建索引

```bash
python build_index.py
```

这会读取 `documents/` 目录中的所有文档，生成向量索引。

预期输出：
```
=== 开始构建向量索引 ===

步骤 1/4: 加载文档...
已加载: 防洪知识.txt
已加载: 水库调度.txt
已加载: 河道治理.md
已加载: 水资源管理.txt
已加载: 水土保持.txt

步骤 2/4: 切分文本...
  共切分出 XX 个文本块

步骤 3/4: 向量化...
  向量维度: (XX, 512)

步骤 4/4: 构建并保存 FAISS 索引...

=== 索引构建完成 ===
```

## 第四步：启动系统

```bash
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`

## 演示流程

1. 在输入框输入问题，例如："什么是防洪标准？"
2. 点击"提交问题"按钮
3. 观察系统展示的：
   - 检索到的知识片段（Top-3）
   - 每个片段的来源文件和相似度得分
   - 基于检索结果生成的答案

## 测试相关性过滤

为了演示系统的智能过滤功能，可以尝试输入非水利领域的问题：
- "如何做红烧肉？"
- "Python 如何读取文件？"

系统会提示"知识库中未检索到足够相关信息"，不会强行回答。

## 常见问题

**Q: 提示找不到模块？**
A: 确保已安装所有依赖：`pip install -r requirements.txt`

**Q: 提示"环境变量配置错误"？**
A: 检查 .env 文件是否存在，API Key 是否正确填写（不能是默认值）

**Q: API 调用失败？**
A: 检查 `.env` 文件中的 API Key 是否正确，网络是否能访问 API 地址

**Q: 如何添加新文档？**
A: 将文档放入 `documents/` 目录，重新运行 `python build_index.py`

**Q: 支持哪些文档格式？**
A: 目前支持 .txt、.md、.docx 格式
