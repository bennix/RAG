import requests
import json
from config import Config

class OllamaClient:
    def __init__(self):
        self.base_url = Config.OLLAMA_BASE_URL
        
    def get_available_models(self):
        try:
            response = requests.get(f"{self.base_url}{Config.MODELS_LIST_ENDPOINT}")
            if response.status_code == 200:
                models_data = response.json()
                return [model['name'] for model in models_data.get('models', [])]
            return []
        except Exception as e:
            print(f"获取模型列表失败: {e}")
            return []
    
    def generate_response(self, model_name, prompt, system_message=None):
        try:
            payload = {
                "model": model_name,
                "prompt": prompt,
                "stream": False
            }
            
            if system_message:
                payload["system"] = system_message
                
            response = requests.post(
                f"{self.base_url}{Config.GENERATE_ENDPOINT}",
                json=payload,
                timeout=120
            )
            
            if response.status_code == 200:
                return response.json().get('response', '')
            else:
                return f"错误: HTTP {response.status_code}"
                
        except Exception as e:
            print(f"生成回复失败: {e}")
            return f"生成回复时出错: {str(e)}"
    
    def is_model_available(self, model_name):
        available_models = self.get_available_models()
        return model_name in available_models