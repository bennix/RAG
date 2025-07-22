let selectedModel = '';
let isProcessing = false;

// 页面加载完成后的初始化
document.addEventListener('DOMContentLoaded', function() {
    loadDocuments();
    updateSystemStatus();
    
    // 模型选择事件
    document.getElementById('modelSelect').addEventListener('change', function(e) {
        selectedModel = e.target.value;
        updateModelStatus();
    });
});

// 更新模型状态
function updateModelStatus() {
    const statusEl = document.getElementById('modelStatus');
    if (selectedModel) {
        statusEl.textContent = `已选择: ${selectedModel}`;
        statusEl.className = 'status success';
    } else {
        statusEl.textContent = '请选择模型';
        statusEl.className = 'status';
    }
}

// 文件上传
async function uploadFiles() {
    const fileInput = document.getElementById('fileInput');
    const files = fileInput.files;
    const statusEl = document.getElementById('uploadStatus');
    
    if (files.length === 0) {
        statusEl.textContent = '请选择文件';
        statusEl.className = 'status error';
        return;
    }
    
    statusEl.innerHTML = '上传中... <div class="loading"></div>';
    statusEl.className = 'status loading';
    
    const formData = new FormData();
    for (let file of files) {
        formData.append('files', file);
    }
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            statusEl.textContent = `成功上传 ${result.uploaded_count} 个文件`;
            statusEl.className = 'status success';
            fileInput.value = '';
            loadDocuments();
            updateSystemStatus();
        } else {
            statusEl.textContent = `上传失败: ${result.error}`;
            statusEl.className = 'status error';
        }
    } catch (error) {
        statusEl.textContent = `上传错误: ${error.message}`;
        statusEl.className = 'status error';
    }
}

// 加载文档列表
async function loadDocuments() {
    try {
        const response = await fetch('/documents');
        const result = await response.json();
        
        const container = document.getElementById('documentsContainer');
        if (result.files && Object.keys(result.files).length > 0) {
            container.innerHTML = '';
            for (const [fileHash, fileInfo] of Object.entries(result.files)) {
                const fileDiv = document.createElement('div');
                fileDiv.className = 'file-item';
                fileDiv.innerHTML = `
                    <div class="file-info">
                        <div class="file-name">${fileInfo.original_name}</div>
                        <div class="file-meta">
                            上传时间: ${new Date(fileInfo.upload_time).toLocaleString()} | 
                            大小: ${formatFileSize(fileInfo.file_size)} | 
                            状态: ${fileInfo.processed ? '已处理' : '未处理'}
                        </div>
                    </div>
                    <div class="file-actions">
                        ${!fileInfo.processed ? 
                            `<button onclick="processDocument('${fileHash}')">处理文档</button>` : 
                            '<span class="status success">✓ 已处理</span>'
                        }
                        <button class="delete-btn" onclick="deleteDocument('${fileHash}')">删除</button>
                    </div>
                `;
                container.appendChild(fileDiv);
            }
        } else {
            container.innerHTML = '<p>暂无上传的文档</p>';
        }
    } catch (error) {
        console.error('加载文档列表失败:', error);
    }
}

// 处理文档
async function processDocument(fileHash) {
    try {
        const response = await fetch('/process', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({file_hash: fileHash})
        });
        
        const result = await response.json();
        if (result.success) {
            loadDocuments();
            updateSystemStatus();
        } else {
            alert(`处理失败: ${result.error}`);
        }
    } catch (error) {
        alert(`处理错误: ${error.message}`);
    }
}

// 删除文档
async function deleteDocument(fileHash) {
    if (!confirm('确定要删除这个文档吗？')) {
        return;
    }
    
    try {
        const response = await fetch('/delete', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({file_hash: fileHash})
        });
        
        const result = await response.json();
        if (result.success) {
            loadDocuments();
            updateSystemStatus();
        } else {
            alert(`删除失败: ${result.error}`);
        }
    } catch (error) {
        alert(`删除错误: ${error.message}`);
    }
}

// 提问
async function askQuestion() {
    const questionInput = document.getElementById('questionInput');
    const question = questionInput.value.trim();
    
    if (!question) {
        alert('请输入问题');
        return;
    }
    
    if (!selectedModel) {
        alert('请先选择模型');
        return;
    }
    
    if (isProcessing) {
        return;
    }
    
    isProcessing = true;
    questionInput.disabled = true;
    
    // 添加用户消息到聊天历史
    addMessageToChat(question, 'user');
    questionInput.value = '';
    
    // 添加加载消息
    const loadingId = addMessageToChat('正在思考中...', 'assistant', true);
    
    try {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                question: question,
                model: selectedModel
            })
        });
        
        const result = await response.json();
        
        // 移除加载消息
        removeMessage(loadingId);
        
        if (result.success) {
            addMessageToChat(result.answer, 'assistant');
            // 显示相关文档
            if (result.sources && result.sources.length > 0) {
                let sourcesText = '\n\n参考文档:\n';
                result.sources.forEach((source, index) => {
                    sourcesText += `${index + 1}. ${source.metadata.file_name} (相似度: ${(source.score * 100).toFixed(1)}%)\n`;
                });
                addMessageToChat(sourcesText, 'assistant');
            }
        } else {
            addMessageToChat(`错误: ${result.error}`, 'assistant');
        }
    } catch (error) {
        removeMessage(loadingId);
        addMessageToChat(`请求失败: ${error.message}`, 'assistant');
    }
    
    isProcessing = false;
    questionInput.disabled = false;
    questionInput.focus();
}

// 添加消息到聊天历史
function addMessageToChat(message, type, isLoading = false) {
    const chatHistory = document.getElementById('chatHistory');
    const messageDiv = document.createElement('div');
    const messageId = 'msg_' + Date.now();
    messageDiv.id = messageId;
    messageDiv.className = `message ${type}-message${isLoading ? ' loading-message' : ''}`;
    
    // 对于assistant消息，使用Markdown渲染
    if (type === 'assistant' && typeof marked !== 'undefined' && !isLoading) {
        try {
            // 配置marked选项
            marked.setOptions({
                breaks: true,
                gfm: true
            });
            messageDiv.innerHTML = marked.parse(message);
        } catch (error) {
            // 如果Markdown解析失败，回退到普通文本处理
            messageDiv.innerHTML = message.replace(/\n/g, '<br>');
        }
    } else {
        // 用户消息和加载消息使用普通文本处理
        messageDiv.innerHTML = message.replace(/\n/g, '<br>');
    }
    
    chatHistory.appendChild(messageDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
    
    return messageId;
}

// 移除消息
function removeMessage(messageId) {
    const messageEl = document.getElementById(messageId);
    if (messageEl) {
        messageEl.remove();
    }
}

// 键盘事件处理
function handleKeyPress(event) {
    if (event.key === 'Enter') {
        askQuestion();
    }
}

// 更新系统状态
async function updateSystemStatus() {
    try {
        const response = await fetch('/status');
        const result = await response.json();
        
        document.getElementById('vectorStats').textContent = 
            `${result.total_documents} 个文档片段`;
        document.getElementById('processedDocs').textContent = 
            result.unique_files;
    } catch (error) {
        console.error('更新系统状态失败:', error);
    }
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 清除对话记录
function clearChatHistory() {
    if (!confirm('确定要清除所有对话记录吗？')) {
        return;
    }
    
    const chatHistory = document.getElementById('chatHistory');
    chatHistory.innerHTML = '';
    
    const statusEl = document.getElementById('clearStatus');
    statusEl.textContent = '已清除对话记录';
    statusEl.className = 'status success';
    setTimeout(() => {
        statusEl.textContent = '';
        statusEl.className = 'status';
    }, 3000);
}

// 清除向量数据库
async function clearVectorDatabase() {
    if (!confirm('确定要清除向量数据库吗？这将需要重新处理所有文档。')) {
        return;
    }
    
    const statusEl = document.getElementById('clearStatus');
    statusEl.innerHTML = '清除中... <div class="loading"></div>';
    statusEl.className = 'status loading';
    
    try {
        const response = await fetch('/clear/vectors', {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            statusEl.textContent = result.message;
            statusEl.className = 'status success';
            loadDocuments();
            updateSystemStatus();
        } else {
            statusEl.textContent = `清除失败: ${result.error}`;
            statusEl.className = 'status error';
        }
    } catch (error) {
        statusEl.textContent = `清除错误: ${error.message}`;
        statusEl.className = 'status error';
    }
    
    setTimeout(() => {
        statusEl.textContent = '';
        statusEl.className = 'status';
    }, 5000);
}

// 清除所有文件
async function clearAllFiles() {
    if (!confirm('确定要清除所有上传的文件吗？这个操作不可撤销。')) {
        return;
    }
    
    const statusEl = document.getElementById('clearStatus');
    statusEl.innerHTML = '清除中... <div class="loading"></div>';
    statusEl.className = 'status loading';
    
    try {
        const response = await fetch('/clear/files', {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            statusEl.textContent = result.message;
            statusEl.className = 'status success';
            loadDocuments();
            updateSystemStatus();
        } else {
            statusEl.textContent = `清除失败: ${result.error}`;
            statusEl.className = 'status error';
        }
    } catch (error) {
        statusEl.textContent = `清除错误: ${error.message}`;
        statusEl.className = 'status error';
    }
    
    setTimeout(() => {
        statusEl.textContent = '';
        statusEl.className = 'status';
    }, 5000);
}

// 清除所有数据
async function clearAllData() {
    if (!confirm('确定要清除所有数据吗？包括：\n- 所有上传的文件\n- 向量数据库\n- 对话记录\n\n这个操作不可撤销！')) {
        return;
    }
    
    const statusEl = document.getElementById('clearStatus');
    statusEl.innerHTML = '清除中... <div class="loading"></div>';
    statusEl.className = 'status loading';
    
    try {
        const response = await fetch('/clear/all', {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            statusEl.textContent = result.message;
            statusEl.className = 'status success';
            
            // 清除前端数据
            const chatHistory = document.getElementById('chatHistory');
            chatHistory.innerHTML = '';
            
            loadDocuments();
            updateSystemStatus();
        } else {
            statusEl.textContent = `清除失败: ${result.error}`;
            statusEl.className = 'status error';
        }
    } catch (error) {
        statusEl.textContent = `清除错误: ${error.message}`;
        statusEl.className = 'status error';
    }
    
    setTimeout(() => {
        statusEl.textContent = '';
        statusEl.className = 'status';
    }, 5000);
}