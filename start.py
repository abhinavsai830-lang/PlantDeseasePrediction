#!/usr/bin/env python3
"""
PlantAI Application Launcher
Run this script to start the application from anywhere
"""

import os
import sys
import subprocess
from pathlib import Path

from app.env_loader import load_local_env

# Get the directory where this script is located
SCRIPT_DIR = Path(__file__).parent.absolute()
load_local_env()

def main():
    """Main entry point"""
    
    print("="*60)
    print(" 🌿 PlantAI - Crop Disease Detection System 🌿")
    print("="*60)
    print()
    
    # Check if we're in the right directory
    if not (SCRIPT_DIR / "run.py").exists():
        print("❌ Error: run.py not found!")
        print(f"   Current directory: {SCRIPT_DIR}")
        print("   Please make sure you're in the PlantAI project directory")
        sys.exit(1)
    
    # Check if virtual environment exists
    venv_path = SCRIPT_DIR / ".venv"
    if not venv_path.exists():
        print("⚠️  Virtual environment not found!")
        print("   Run: python -m venv .venv")
        print("   Then activate it and install requirements")
        sys.exit(1)
    
    print("✓ Project directory verified")
    print(f"  Location: {SCRIPT_DIR}")
    print()
    
    # Change to project directory
    os.chdir(SCRIPT_DIR)
    
    # Get configuration
    host = os.getenv("HOST", "127.0.0.1")
    port = os.getenv("PORT", "8000")
    reload_flag = os.getenv("RELOAD", "True").lower() == "true"
    
    print("🚀 Starting PlantAI server...")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Auto-reload: {'Yes' if reload_flag else 'No'}")
    print()
    print("📝 Access the application at:")
    print(f"   http://{host}:{port}")
    print()
    print("Press Ctrl+C to stop the server")
    print("-"*60)
    print()
    
    # Build the uvicorn command
    cmd = [
        sys.executable, "-m", "uvicorn",
        "run:app",
        "--host", host,
        "--port", port,
    ]
    
    if reload_flag:
        cmd.append("--reload")
    
    try:
        # Start the server
        subprocess.run(cmd, check=False)
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
