import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from config import Config

class VectorStore:
    def __init__(self):
        self.embedding_model = SentenceTransformer(Config.EMBEDDING_MODEL)
        self.index = None
        self.documents = []
        self.metadata = []
        self.vector_db_path = Config.VECTOR_DB_PATH
        self.index_file = os.path.join(self.vector_db_path, "faiss_index")
        self.metadata_file = os.path.join(self.vector_db_path, "metadata.json")
        
        Config.ensure_directories()
        self.load_existing_index()
    
    def load_existing_index(self):
        try:
            if os.path.exists(self.index_file) and os.path.exists(self.metadata_file):
                self.index = faiss.read_index(self.index_file)
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.documents = data.get('documents', [])
                    self.metadata = data.get('metadata', [])
                print(f"已加载现有索引，包含 {len(self.documents)} 个文档片段")
            else:
                self.initialize_new_index()
        except Exception as e:
            print(f"加载索引失败: {e}")
            self.initialize_new_index()
    
    def initialize_new_index(self):
        dimension = self.embedding_model.get_sentence_embedding_dimension()
        self.index = faiss.IndexFlatIP(dimension)  # 使用内积相似度
        self.documents = []
        self.metadata = []
        print("初始化新的向量索引")
    
    def add_documents(self, texts, file_metadata):
        embeddings = self.embedding_model.encode(texts)
        embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)  # 归一化
        
        self.index.add(embeddings.astype('float32'))
        
        for i, text in enumerate(texts):
            self.documents.append(text)
            self.metadata.append({
                'file_name': file_metadata['file_name'],
                'file_path': file_metadata['file_path'],
                'chunk_id': len(self.documents),
                'upload_time': file_metadata['upload_time']
            })
        
        self.save_index()
        print(f"已添加 {len(texts)} 个文档片段到向量数据库")
    
    def search(self, query, k=5):
        if len(self.documents) == 0:
            return []
        
        query_embedding = self.embedding_model.encode([query])
        query_embedding = query_embedding / np.linalg.norm(query_embedding, axis=1, keepdims=True)
        
        scores, indices = self.index.search(query_embedding.astype('float32'), k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.documents):  # 确保索引有效
                results.append({
                    'text': self.documents[idx],
                    'score': float(score),
                    'metadata': self.metadata[idx]
                })
        
        return results
    
    def save_index(self):
        try:
            faiss.write_index(self.index, self.index_file)
            
            data = {
                'documents': self.documents,
                'metadata': self.metadata
            }
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
        except Exception as e:
            print(f"保存索引失败: {e}")
    
    def get_statistics(self):
        return {
            'total_documents': len(self.documents),
            'unique_files': len(set(meta['file_name'] for meta in self.metadata))
        }
    
    def clear_all(self):
        """清除所有向量数据"""
        try:
            # 删除索引文件
            if os.path.exists(self.index_file):
                os.remove(self.index_file)
            if os.path.exists(self.metadata_file):
                os.remove(self.metadata_file)
            
            # 重新初始化
            self.initialize_new_index()
            print("已清除所有向量数据")
            return True
        except Exception as e:
            print(f"清除向量数据失败: {e}")
            return False