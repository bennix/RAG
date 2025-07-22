import os
import uuid
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from datetime import datetime

from config import Config
from ollama_client import OllamaClient
from vector_store import VectorStore
from file_manager import FileIndexManager
from document_processor import DocumentProcessor

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB上传限制

# 初始化组件
ollama_client = OllamaClient()
vector_store = VectorStore()
file_manager = FileIndexManager()
doc_processor = DocumentProcessor()

# 确保目录存在
Config.ensure_directories()

@app.route('/')
def index():
    """主页"""
    available_models = ollama_client.get_available_models()
    return render_template('index.html', available_models=available_models)

@app.route('/upload', methods=['POST'])
def upload_files():
    """上传文件"""
    try:
        if 'files' not in request.files:
            return jsonify({'success': False, 'error': '没有选择文件'})
        
        files = request.files.getlist('files')
        uploaded_count = 0
        
        for file in files:
            if file.filename == '':
                continue
                
            # 检查文件类型
            file_ext = os.path.splitext(file.filename)[1].lower()
            if file_ext not in Config.SUPPORTED_FILE_TYPES:
                continue
            
            # 保存原始文件名用于显示
            original_filename = file.filename
            
            # 生成安全的文件名用于存储
            safe_filename = secure_filename(file.filename)
            if not safe_filename:  # 如果secure_filename处理后为空，使用扩展名
                file_ext = os.path.splitext(file.filename)[1]
                safe_filename = f"file{file_ext}"
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            unique_filename = f"{timestamp}_{uuid.uuid4().hex[:8]}_{safe_filename}"
            
            # 保存文件
            file_path = os.path.join(Config.LOCAL_MEMORY_PATH, unique_filename)
            file.save(file_path)
            
            # 添加到索引，使用原始文件名
            file_manager.add_file(file_path, original_filename)
            uploaded_count += 1
        
        return jsonify({
            'success': True, 
            'uploaded_count': uploaded_count,
            'message': f'成功上传 {uploaded_count} 个文件'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/documents')
def get_documents():
    """获取文档列表"""
    try:
        files = file_manager.get_all_files()
        return jsonify({'success': True, 'files': files})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/process', methods=['POST'])
def process_document():
    """处理文档并向量化"""
    try:
        data = request.get_json()
        file_hash = data.get('file_hash')
        
        if not file_hash:
            return jsonify({'success': False, 'error': '缺少文件哈希'})
        
        file_info = file_manager.get_file_info(file_hash)
        if not file_info:
            return jsonify({'success': False, 'error': '文件不存在'})
        
        if file_info['processed']:
            return jsonify({'success': False, 'error': '文件已处理过'})
        
        # 处理文档
        chunks = doc_processor.process_file(file_info['file_path'])
        
        if not chunks:
            return jsonify({'success': False, 'error': '文档处理后无内容'})
        
        # 添加到向量数据库
        file_metadata = {
            'file_name': file_info['original_name'],
            'file_path': file_info['file_path'],
            'upload_time': file_info['upload_time']
        }
        
        vector_store.add_documents(chunks, file_metadata)
        
        # 标记为已处理
        file_manager.mark_processed(file_hash)
        
        return jsonify({
            'success': True, 
            'message': f'成功处理文档，生成 {len(chunks)} 个文本片段'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/delete', methods=['POST'])
def delete_document():
    """删除文档"""
    try:
        data = request.get_json()
        file_hash = data.get('file_hash')
        
        if not file_hash:
            return jsonify({'success': False, 'error': '缺少文件哈希'})
        
        success = file_manager.delete_file(file_hash)
        if success:
            return jsonify({'success': True, 'message': '文档删除成功'})
        else:
            return jsonify({'success': False, 'error': '文档删除失败'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/ask', methods=['POST'])
def ask_question():
    """问答接口"""
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        model_name = data.get('model', '').strip()
        
        if not question:
            return jsonify({'success': False, 'error': '问题不能为空'})
        
        if not model_name:
            return jsonify({'success': False, 'error': '请选择模型'})
        
        # 检查模型是否可用
        if not ollama_client.is_model_available(model_name):
            return jsonify({'success': False, 'error': f'模型 {model_name} 不可用'})
        
        # 向量检索相关文档
        relevant_docs = vector_store.search(question, k=3)
        
        if not relevant_docs:
            # 如果没有相关文档，直接回答
            system_message = "你是一个智能助手，请根据用户的问题提供准确、有帮助的回答。"
            answer = ollama_client.generate_response(model_name, question, system_message)
            
            return jsonify({
                'success': True,
                'answer': answer,
                'sources': []
            })
        
        # 构建上下文
        context = "\n\n".join([doc['text'] for doc in relevant_docs])
        
        # 构建提示词
        system_message = """你是一个智能问答助手。请根据提供的上下文信息回答用户的问题。

上下文信息:
{context}

请注意:
1. 优先使用提供的上下文信息来回答问题
2. 如果上下文中没有相关信息，请说明并提供你的一般性回答
3. 回答要准确、清晰、有条理
4. 用中文回答""".format(context=context)
        
        # 生成回答
        answer = ollama_client.generate_response(model_name, question, system_message)
        
        return jsonify({
            'success': True,
            'answer': answer,
            'sources': relevant_docs[:3]  # 返回前3个相关文档
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/status')
def get_status():
    """获取系统状态"""
    try:
        stats = vector_store.get_statistics()
        return jsonify({
            'success': True,
            'total_documents': stats['total_documents'],
            'unique_files': stats['unique_files'],
            'available_models': ollama_client.get_available_models()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/clear/all', methods=['POST'])
def clear_all_data():
    """清除所有数据（文件、向量数据库、对话记录）"""
    try:
        # 清除向量数据库
        vector_cleared = vector_store.clear_all()
        
        # 清除文件索引和文件
        files_cleared = file_manager.clear_all()
        
        if vector_cleared and files_cleared:
            return jsonify({
                'success': True,
                'message': '已清除所有数据：文件、向量数据库和对话记录'
            })
        else:
            return jsonify({
                'success': False,
                'error': '部分数据清除失败'
            })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/clear/vectors', methods=['POST'])
def clear_vectors():
    """仅清除向量数据库"""
    try:
        success = vector_store.clear_all()
        if success:
            # 重置所有文件的处理状态
            for file_hash in file_manager.index_data["files"]:
                file_manager.index_data["files"][file_hash]["processed"] = False
            file_manager.save_index()
            
            return jsonify({
                'success': True,
                'message': '已清除向量数据库，文件需要重新处理'
            })
        else:
            return jsonify({'success': False, 'error': '清除向量数据库失败'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/clear/files', methods=['POST'])
def clear_files():
    """仅清除上传的文件"""
    try:
        success = file_manager.clear_all()
        if success:
            return jsonify({
                'success': True,
                'message': '已清除所有上传的文件'
            })
        else:
            return jsonify({'success': False, 'error': '清除文件失败'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("正在启动 RAG 智能问答系统...")
    print(f"LocalMemory 文件夹: {os.path.abspath(Config.LOCAL_MEMORY_PATH)}")
    print(f"向量数据库文件夹: {os.path.abspath(Config.VECTOR_DB_PATH)}")
    print("系统启动成功！请访问 http://localhost:8080")
    
    app.run(debug=True, host='0.0.0.0', port=8080)