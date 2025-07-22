#!/usr/bin/env python3
"""
RAG 智能问答系统启动脚本
"""
import sys
import subprocess
import os

def check_ollama():
    """检查Ollama是否运行"""
    try:
        result = subprocess.run(['ollama', 'list'], 
                              capture_output=True, text=True, check=True)
        print("✅ Ollama服务正常运行")
        print("可用模型:")
        print(result.stdout)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Ollama服务未运行或未安装")
        print("请确保:")
        print("1. 已安装Ollama: https://ollama.com/")
        print("2. Ollama服务正在运行: ollama serve")
        print("3. 已下载模型: ollama pull gemma3:latest")
        return False

def install_requirements():
    """安装依赖包"""
    print("正在安装Python依赖包...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], 
                      check=True)
        print("✅ 依赖包安装完成")
        return True
    except subprocess.CalledProcessError:
        print("❌ 依赖包安装失败")
        return False

def main():
    print("🚀 启动 RAG 智能问答系统")
    print("=" * 50)
    
    # 检查requirements.txt
    if not os.path.exists('requirements.txt'):
        print("❌ requirements.txt 文件不存在")
        return
    
    # 安装依赖
    if not install_requirements():
        return
    
    # 检查Ollama
    if not check_ollama():
        return
    
    # 启动Flask应用
    print("\n🌟 正在启动Web应用...")
    print("访问地址: http://localhost:8080")
    print("按 Ctrl+C 停止服务")
    print("=" * 50)
    
    try:
        import app
    except ImportError as e:
        print(f"❌ 导入应用失败: {e}")
        print("请确保所有Python文件都已正确创建")

if __name__ == '__main__':
    main()