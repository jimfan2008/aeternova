#!/usr/bin/env python3
"""Aeternova Automated Test Execution Script"""

import subprocess
import sys
import time
import os
import platform

def run_cmd(cmd, cwd=None, check=True):
    """Run a command and return the result"""
    print(f"[CMD] {cmd}")
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        if check and result.returncode != 0:
            raise RuntimeError(f"Command failed with exit code {result.returncode}")
        return result
    except Exception as e:
        print(f"[ERROR] {e}")
        raise

def check_docker():
    """Check if Docker is running"""
    print("\n" + "="*50)
    print("[Step 1] Checking Docker...")
    print("="*50)
    
    try:
        result = run_cmd("docker version", check=False)
        if result.returncode == 0:
            print("[OK] Docker is running")
            return True
        else:
            print("[ERROR] Docker not found or not running")
            print("Please start Docker Desktop first")
            return False
    except Exception as e:
        print(f"[ERROR] Docker check failed: {e}")
        return False

def stop_existing_services():
    """Stop existing Docker services"""
    print("\n" + "="*50)
    print("[Step 2] Stopping existing services...")
    print("="*50)
    
    try:
        run_cmd("docker compose down", check=False)
        print("[OK] Existing services stopped")
    except Exception as e:
        print(f"[WARN] Failed to stop services: {e}")

def start_services():
    """Start Docker services"""
    print("\n" + "="*50)
    print("[Step 3] Starting services...")
    print("[INFO] Using ports: Frontend=18080, Backend=39000")
    print("[INFO] This may take several minutes...")
    print("="*50)
    
    try:
        run_cmd("docker compose up -d --build", check=True)
        print("[OK] Services started")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to start services: {e}")
        return False

def check_service_status():
    """Check Docker service status"""
    print("\n" + "="*50)
    print("[Step 4] Checking service status...")
    print("="*50)
    
    try:
        run_cmd("docker compose ps", check=False)
        return True
    except Exception as e:
        print(f"[WARN] Failed to check status: {e}")
        return False

def wait_for_backend(max_retries=12, retry_interval=10):
    """Wait for backend to be ready"""
    print("\n" + "="*50)
    print("[Step 5] Waiting for backend to be ready...")
    print("="*50)
    
    import urllib.request
    import urllib.error
    
    health_url = "http://localhost:39000/health"
    print(f"[INFO] Waiting for backend at {health_url}")
    
    for i in range(max_retries):
        try:
            response = urllib.request.urlopen(health_url, timeout=5)
            if response.getcode() == 200:
                print("[OK] Backend is healthy")
                return True
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            print(f"[RETRY {i+1}/{max_retries}] Backend not ready yet: {e}")
            time.sleep(retry_interval)
    
    print("[ERROR] Backend health check failed after all retries")
    print("\n[INFO] Last 50 lines of backend logs:")
    run_cmd("docker compose logs aeternova-backend --tail=50", check=False)
    return False

def check_frontend():
    """Check if frontend is accessible"""
    print("\n" + "="*50)
    print("[Step 6] Checking frontend...")
    print("="*50)
    
    import urllib.request
    import urllib.error
    
    frontend_url = "http://localhost:18080"
    print(f"[INFO] Checking frontend at {frontend_url}")
    
    try:
        response = urllib.request.urlopen(frontend_url, timeout=10)
        if response.getcode() == 200:
            print("[OK] Frontend is accessible")
            return True
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        print(f"[WARN] Frontend check failed: {e}")
    
    return False

def run_python_tests():
    """Run Python unit tests"""
    print("\n" + "="*50)
    print("[Step 7] Running Python unit tests...")
    print("="*50)
    
    try:
        run_cmd("python -m pytest tests/backend/ -v --tb=short -x", check=True)
        print("[OK] Python unit tests passed")
        return True
    except Exception as e:
        print(f"[ERROR] Python tests failed: {e}")
        return False

def main():
    """Main function"""
    print("\n" + "="*50)
    print("  Aeternova Automated Test Execution")
    print("="*50)
    
    # Set working directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(f"[INFO] Working directory: {os.getcwd()}")
    
    # Step 1: Check Docker
    if not check_docker():
        return 1
    
    # Step 2: Stop existing services
    stop_existing_services()
    
    # Step 3: Start services
    if not start_services():
        return 1
    
    # Step 4: Wait for initial startup
    print("\n[INFO] Waiting 30 seconds for initial startup...")
    time.sleep(30)
    
    # Step 5: Check service status
    check_service_status()
    
    # Step 6: Wait for backend
    if not wait_for_backend():
        return 1
    
    # Step 7: Check frontend
    check_frontend()
    
    # Step 8: Run Python tests
    run_python_tests()
    
    # Summary
    print("\n" + "="*50)
    print("  Test Execution Complete")
    print("="*50)
    print("\nService URLs:")
    print("  Frontend:    http://localhost:18080")
    print("  Backend:     http://localhost:39000")
    print("  Health:      http://localhost:39000/health")
    print("  API Docs:    http://localhost:39000/docs")
    print("\nTo run Playwright tests manually:")
    print("  npx playwright test tests/e2e/e2e.spec.ts --reporter=list")
    print("\n" + "="*50)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
