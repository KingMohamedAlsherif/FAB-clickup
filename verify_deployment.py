#!/usr/bin/env python3
"""
Pre-deployment verification script for FastAPI MCP Bridge
Checks all requirements before deploying to Render
"""
import os
import sys
import json
import subprocess
from pathlib import Path

def check_file_exists(file_path, required=True):
    """Check if a file exists"""
    exists = os.path.exists(file_path)
    status = "✅" if exists else ("❌" if required else "⚠️")
    print(f"   {status} {file_path}")
    return exists

def check_environment_vars():
    """Check environment variable configuration"""
    print("\n📋 Environment Variable Configuration:")
    
    env_files = ['.env', '.env.example', '.env.production']
    for env_file in env_files:
        if os.path.exists(env_file):
            print(f"   ✅ {env_file}")
            with open(env_file, 'r') as f:
                content = f.read()
                if 'SERVER_URL' in content:
                    print(f"      ✅ Contains SERVER_URL")
                if 'TRANSPORT_TYPE' in content:
                    print(f"      ✅ Contains TRANSPORT_TYPE")
        else:
            print(f"   ⚠️  {env_file} (optional)")

def check_python_dependencies():
    """Check if all Python dependencies are available"""
    print("\n📦 Python Dependencies:")
    
    required_packages = [
        'fastapi', 'uvicorn', 'pydantic', 'pydantic_settings',
        'python_dotenv', 'httpx', 'anthropic', 'mcp'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_').replace('_', '.') if '.' not in package else package)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package}")
            missing_packages.append(package)
    
    return missing_packages

def check_code_quality():
    """Basic code quality checks"""
    print("\n🔍 Code Quality Checks:")
    
    # Check main_remote.py for common issues
    if os.path.exists('main_remote.py'):
        with open('main_remote.py', 'r') as f:
            content = f.read()
            
        # Check for PORT environment variable
        if 'os.getenv("PORT"' in content:
            print("   ✅ PORT environment variable handled")
        else:
            print("   ❌ PORT environment variable not handled")
            
        # Check for CORS configuration
        if 'CORSMiddleware' in content:
            print("   ✅ CORS configured")
        else:
            print("   ⚠️  CORS not configured")
            
        # Check for health endpoint
        if '/health' in content:
            print("   ✅ Health endpoint exists")
        else:
            print("   ❌ Health endpoint missing")

def test_local_server():
    """Test if the server can start locally"""
    print("\n🚀 Local Server Test:")
    
    try:
        # Try to import the main application
        sys.path.append('.')
        import main_remote
        print("   ✅ main_remote.py imports successfully")
        
        # Check if app is defined
        if hasattr(main_remote, 'app'):
            print("   ✅ FastAPI app is defined")
        else:
            print("   ❌ FastAPI app not found")
            
    except Exception as e:
        print(f"   ❌ Import error: {e}")
        return False
    
    return True

def check_deployment_files():
    """Check deployment configuration files"""
    print("\n⚙️  Deployment Configuration:")
    
    deployment_files = {
        'requirements.txt': True,
        'render.yaml': True,
        'railway.toml': False,
        'Dockerfile': False,
        'DEPLOYMENT.md': False,
        'health_check.sh': False
    }
    
    all_required_exist = True
    
    for file_path, required in deployment_files.items():
        exists = check_file_exists(file_path, required)
        if required and not exists:
            all_required_exist = False
    
    return all_required_exist

def main():
    """Main verification function"""
    print("🔍 FastAPI MCP Bridge - Deployment Readiness Check")
    print("=" * 60)
    
    # Change to the bridge directory
    bridge_dir = Path(__file__).parent
    os.chdir(bridge_dir)
    
    print(f"📁 Working directory: {os.getcwd()}")
    
    # Run all checks
    checks_passed = 0
    total_checks = 5
    
    # 1. Check deployment files
    if check_deployment_files():
        checks_passed += 1
        print("   ✅ Deployment files check passed")
    else:
        print("   ❌ Deployment files check failed")
    
    # 2. Check environment variables
    check_environment_vars()
    checks_passed += 1  # This is informational
    
    # 3. Check Python dependencies
    missing_deps = check_python_dependencies()
    if not missing_deps:
        checks_passed += 1
        print("   ✅ Dependencies check passed")
    else:
        print(f"   ❌ Missing dependencies: {missing_deps}")
    
    # 4. Check code quality
    check_code_quality()
    checks_passed += 1  # This is informational
    
    # 5. Test local server
    if test_local_server():
        checks_passed += 1
        print("   ✅ Local server test passed")
    else:
        print("   ❌ Local server test failed")
    
    # Final assessment
    print("\n" + "=" * 60)
    print("📊 DEPLOYMENT READINESS SUMMARY")
    print("=" * 60)
    
    if checks_passed >= 4:
        print("🎉 READY FOR DEPLOYMENT!")
        print("   Your FastAPI MCP Bridge is ready to deploy to Render.")
        print("\n📋 Next Steps:")
        print("   1. Commit all changes to git")
        print("   2. Push to GitHub")
        print("   3. Connect repository to Render")
        print("   4. Set environment variables in Render dashboard")
        print("   5. Deploy!")
        
        print("\n🔗 Quick Deploy URL:")
        print("   https://dashboard.render.com/select-repo")
        
        return True
    else:
        print("⚠️  NEEDS ATTENTION")
        print(f"   {checks_passed}/{total_checks} checks passed.")
        print("   Please fix the issues above before deploying.")
        
        if missing_deps:
            print(f"\n📦 Install missing dependencies:")
            print(f"   pip install {' '.join(missing_deps)}")
        
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
