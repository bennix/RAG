import os
import json
import hashlib
from datetime import datetime
from config import Config

class FileIndexManager:
    def __init__(self):
        self.index_file = Config.INDEX_FILE
        self.index_data = self.load_index()
    
    def load_index(self):
        if os.path.exists(self.index_file):
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载索引文件失败: {e}")
                return {"files": {}}
        return {"files": {}}
    
    def save_index(self):
        try:
            with open(self.index_file, 'w', encoding='utf-8') as f:
                json.dump(self.index_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存索引文件失败: {e}")
    
    def add_file(self, file_path, original_name):
        file_hash = self.get_file_hash(file_path)
        file_info = {
            "original_name": original_name,
            "file_path": file_path,
            "file_hash": file_hash,
            "upload_time": datetime.now().isoformat(),
            "file_size": os.path.getsize(file_path),
            "processed": False
        }
        
        self.index_data["files"][file_hash] = file_info
        self.save_index()
        return file_hash
    
    def get_file_info(self, file_hash):
        return self.index_data["files"].get(file_hash)
    
    def mark_processed(self, file_hash):
        if file_hash in self.index_data["files"]:
            self.index_data["files"][file_hash]["processed"] = True
            self.save_index()
    
    def get_all_files(self):
        return self.index_data["files"]
    
    def delete_file(self, file_hash):
        if file_hash in self.index_data["files"]:
            file_info = self.index_data["files"][file_hash]
            if os.path.exists(file_info["file_path"]):
                os.remove(file_info["file_path"])
            del self.index_data["files"][file_hash]
            self.save_index()
            return True
        return False
    
    def get_file_hash(self, file_path):
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def file_exists(self, file_hash):
        return file_hash in self.index_data["files"]
    
    def clear_all(self):
        """清除所有文件索引和文件"""
        try:
            # 删除所有文件
            for file_info in self.index_data["files"].values():
                if os.path.exists(file_info["file_path"]):
                    os.remove(file_info["file_path"])
            
            # 清空索引
            self.index_data = {"files": {}}
            self.save_index()
            print("已清除所有文件和索引")
            return True
        except Exception as e:
            print(f"清除文件失败: {e}")
            return False