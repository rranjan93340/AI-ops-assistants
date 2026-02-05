#!/usr/bin/env python3
"""
Streamlit launcher for AI Operations Assistant
"""
import subprocess
import sys
import os
from config.settings import settings

def main():
    """Launch Streamlit app"""
    # Check if required API keys are configured
    if settings.llm_provider == "gemini" and not settings.gemini_api_key:
        print("❌ Error: Gemini API key not configured in .env file")
        print("Please set GEMINI_API_KEY in your .env file")
        sys.exit(1)
    elif settings.llm_provider == "openai" and not settings.openai_api_key:
        print("❌ Error: OpenAI API key not configured in .env file")
        print("Please set OPENAI_API_KEY in your .env file")
        sys.exit(1)
    
    if not settings.github_token:
        print("⚠️ Warning: GitHub token not configured. GitHub tool may not work.")
    
    if not settings.weather_api_key:
        print("⚠️ Warning: Weather API key not configured. Weather tool may not work.")
    
    print(f"🚀 Starting AI Operations Assistant UI...")
    print(f"📊 LLM Provider: {settings.llm_provider}")
    print(f"🌐 Open your browser and go to: http://localhost:{settings.streamlit_port}")
    print("\nPress Ctrl+C to stop the server\n")
    
    # Run Streamlit
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            "streamlit_app.py",
            "--server.port", str(settings.streamlit_port),
            "--server.address", "localhost",
            "--theme.base", "light"
        ])
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting Streamlit: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()