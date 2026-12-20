# RAG 智能问答系统

> **License / 许可:** Original code authored by bennix: **MITNC-1.0**.
> Upstream and third-party material retain their original terms and notices.
> See [LICENSE](LICENSE) and [LICENSING.md](LICENSING.md) for the current licensing scope.


基于 Python Flask + Ollama 的本地 RAG (Retrieval-Augmented Generation) 智能问答系统。

## 功能特性

- 🤖 **多模型支持**: 支持 Ollama 本地大语言模型 (gemma3, gemma, deepseek-r1 等)
- 📚 **多格式文档**: 支持 PDF、DOCX、TXT、Markdown 文件
- 🔍 **智能检索**: 使用 FAISS + Sentence Transformers 实现高效向量检索
- 💾 **本地存储**: 文档存储在 LocalMemory 文件夹，支持断电恢复
- 📊 **文件管理**: JSON 索引管理，支持文档增删改查
- 🌐 **Web 界面**: 现代化响应式 Web 界面
- ⚡ **实时问答**: 基于上下文的智能问答

## 系统架构

```
RAG系统/
├── app.py              # Flask 主应用
├── config.py           # 配置文件
├── ollama_client.py    # Ollama 客户端
├── vector_store.py     # 向量数据库
├── file_manager.py     # 文件索引管理
├── document_processor.py # 文档处理
├── start.py            # 启动脚本
├── requirements.txt    # Python依赖
├── LocalMemory/        # 本地文档存储
├── vector_db/          # 向量数据库文件
├── templates/          # HTML模板
└── static/             # CSS/JS静态文件
```

## 安装使用

### 1. 环境准备

确保已安装 Python 3.8+ 和 Ollama：

```bash
# 安装 Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 启动 Ollama 服务
ollama serve

# 下载模型（新终端）
ollama pull gemma3:latest
ollama pull gemma:2b
ollama pull deepseek-r1:1.5b
```

### 2. 安装依赖

```bash
# 克隆或下载项目到本地
cd RAG

# 安装 Python 依赖包
pip install -r requirements.txt
```

### 3. 启动系统

```bash
# 使用启动脚本（推荐）
python start.py

# 或直接运行主应用
python app.py
```

### 4. 使用系统

1. 打开浏览器访问 `http://localhost:5000`
2. 选择 Ollama 模型
3. 上传文档（PDF、DOCX、TXT、MD）
4. 处理文档（向量化）
5. 开始智能问答

## 核心组件说明

### Ollama 客户端
- 自动检测可用模型
- 支持流式和非流式对话
- 错误处理和重连机制

### 向量存储系统
- 基于 FAISS 的高效向量检索
- Sentence-BERT 中文向量编码
- 支持增量添加和持久化存储

### 文档处理器
- 多格式文档解析
- 智能文本分块（512字符/块）
- 重叠窗口确保上下文连续性

### 文件索引管理
- JSON 格式文件元数据
- MD5 文件去重
- 处理状态跟踪

## 配置说明

编辑 `config.py` 自定义配置：

```python
class Config:
    OLLAMA_BASE_URL = "http://localhost:11434"  # Ollama服务地址
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"        # 向量编码模型
    CHUNK_SIZE = 512                            # 文档分块大小
    CHUNK_OVERLAP = 50                          # 分块重叠大小
    LOCAL_MEMORY_PATH = "LocalMemory"           # 本地存储路径
```

## 支持的文件格式

- **PDF**: 使用 PyPDF2 提取文本
- **DOCX**: 使用 python-docx 处理Word文档
- **TXT**: 直接读取纯文本
- **Markdown**: 转换HTML后提取文本

## API 接口

- `GET /` - 主页界面
- `POST /upload` - 上传文档
- `GET /documents` - 获取文档列表
- `POST /process` - 处理文档向量化
- `POST /delete` - 删除文档
- `POST /ask` - 智能问答
- `GET /status` - 系统状态

## 故障排除

### Ollama 连接失败
```bash
# 检查 Ollama 服务状态
ollama list

# 重启 Ollama 服务
ollama serve
```

### 模型下载问题
```bash
# 手动下载模型
ollama pull gemma3:latest

# 查看可用模型
ollama list
```

### 依赖安装问题
```bash
# 升级 pip
pip install --upgrade pip

# 重新安装依赖
pip install -r requirements.txt --force-reinstall
```

## 技术栈

- **后端**: Flask, Python 3.8+
- **向量数据库**: FAISS
- **文本嵌入**: Sentence-Transformers
- **大语言模型**: Ollama (Gemma3, DeepSeek-R1等)
- **前端**: HTML5, CSS3, JavaScript
- **文档处理**: PyPDF2, python-docx, markdown

## 性能优化

- 向量检索使用内积相似度，速度快
- 文档分块优化，平衡上下文和检索效率
- 前端异步加载，用户体验流畅
- 本地存储，无网络依赖

## 许可证

[MITNC-1.0](LICENSE) · [Scope / 许可范围](LICENSING.md)

## Official distribution territory and assumption of risk

**Worldwide distribution excluding the European Economic Area (EEA).** The maintainer offers this non-commercial community release outside the EEA. The maintainer distributes this release free of charge, does not display advertisements in it, and does not collect or monetize users’ personal data in connection with its distribution. The EEA comprises the Member States of the European Union, Iceland, Liechtenstein and Norway. The maintainer does not offer official installers, system images, pre-built binaries, binary updates or support to persons located in the EEA. If you are located in the EEA, please do not download these materials from the maintainer’s official distribution channels.

**Source code and future releases.** The license accompanying each version governs that version. For any future version expressly released under separate terms excluding the EEA, persons located in the EEA must not download, clone or compile the covered source code to the extent provided by those terms and permitted by applicable law. This notice preserves rights already granted, including rights under applicable open-source and third-party licenses.

**Disclaimer and user responsibility.** To the fullest extent permitted by applicable law, the software and associated materials are provided “as is,” without warranty of any kind. Users assume the risks of their own acquisition, compilation, installation and use, and are responsible for complying with laws applicable to their conduct. Back up important data, isolate experimental workflows and verify automated output. To the fullest extent permitted by law, the maintainer disclaims liability for loss of data, damage to systems or other loss arising from such use. Mandatory statutory rights and liability that cannot lawfully be excluded remain unaffected.
