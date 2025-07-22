import os

class Config:
    OLLAMA_BASE_URL = "http://localhost:11434"
    MODELS_LIST_ENDPOINT = "/api/tags"
    GENERATE_ENDPOINT = "/api/generate"
    
    LOCAL_MEMORY_PATH = "LocalMemory"
    VECTOR_DB_PATH = "vector_db"
    INDEX_FILE = "file_index.json"
    
    EMBEDDING_MODEL = "all-MiniLM-L6-v2"
    CHUNK_SIZE = 512
    CHUNK_OVERLAP = 50
    
    SUPPORTED_FILE_TYPES = ['.txt', '.pdf', '.docx', '.md']
    
    @staticmethod
    def ensure_directories():
        os.makedirs(Config.LOCAL_MEMORY_PATH, exist_ok=True)
        os.makedirs(Config.VECTOR_DB_PATH, exist_ok=True)