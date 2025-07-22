import os
import re
from datetime import datetime
import docx
import PyPDF2
import markdown
from config import Config

class DocumentProcessor:
    def __init__(self):
        self.chunk_size = Config.CHUNK_SIZE
        self.chunk_overlap = Config.CHUNK_OVERLAP
    
    def process_file(self, file_path):
        file_extension = os.path.splitext(file_path)[1].lower()
        
        # 处理没有扩展名但以特定类型结尾的文件
        if not file_extension:
            filename = os.path.basename(file_path).lower()
            if filename.endswith('_md'):
                file_extension = '.md'
            elif filename.endswith('_txt'):
                file_extension = '.txt'
            elif filename.endswith('_pdf'):
                file_extension = '.pdf'
            elif filename.endswith('_docx'):
                file_extension = '.docx'
        
        if file_extension == '.txt':
            return self.process_txt(file_path)
        elif file_extension == '.pdf':
            return self.process_pdf(file_path)
        elif file_extension == '.docx':
            return self.process_docx(file_path)
        elif file_extension == '.md':
            return self.process_markdown(file_path)
        else:
            raise ValueError(f"不支持的文件类型: {file_extension}")
    
    def process_txt(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return self.split_into_chunks(content)
    
    def process_pdf(self, file_path):
        content = ""
        try:
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    content += page.extract_text() + "\n"
        except Exception as e:
            raise ValueError(f"PDF处理失败: {e}")
        
        return self.split_into_chunks(content)
    
    def process_docx(self, file_path):
        doc = docx.Document(file_path)
        content = ""
        for paragraph in doc.paragraphs:
            content += paragraph.text + "\n"
        
        return self.split_into_chunks(content)
    
    def process_markdown(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        # 转换markdown为纯文本（保持基本结构）
        html = markdown.markdown(md_content)
        # 简单去除HTML标签
        text = re.sub(r'<[^>]+>', '', html)
        
        return self.split_into_chunks(text)
    
    def split_into_chunks(self, text):
        # 清理文本
        text = re.sub(r'\n\s*\n', '\n\n', text)  # 规范化换行
        text = text.strip()
        
        if not text:
            return []
        
        # 按段落分割
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
                
            # 如果当前段落加上新段落超过块大小
            if len(current_chunk) + len(paragraph) + 2 > self.chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    # 添加重叠内容
                    if len(current_chunk) > self.chunk_overlap:
                        current_chunk = current_chunk[-self.chunk_overlap:] + '\n\n' + paragraph
                    else:
                        current_chunk = paragraph
                else:
                    # 如果单个段落就超过块大小，强制分割
                    if len(paragraph) > self.chunk_size:
                        chunks.extend(self.split_long_text(paragraph))
                        current_chunk = ""
                    else:
                        current_chunk = paragraph
            else:
                if current_chunk:
                    current_chunk += '\n\n' + paragraph
                else:
                    current_chunk = paragraph
        
        # 添加最后一个块
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return [chunk for chunk in chunks if len(chunk.strip()) > 50]  # 过滤太短的块
    
    def split_long_text(self, text):
        """分割超长文本"""
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 > self.chunk_size:
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
                    # 保留重叠
                    overlap_words = int(len(current_chunk) * self.chunk_overlap / self.chunk_size)
                    current_chunk = current_chunk[-overlap_words:] if overlap_words > 0 else []
                    current_length = sum(len(w) for w in current_chunk)
                
            current_chunk.append(word)
            current_length += len(word) + 1
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks