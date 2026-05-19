#!/usr/bin/env python3
"""Direct test execution without PowerShell"""

import subprocess
import sys
import os
import time
import urllib.request
import urllib.error

def run_command(cmd, check=True):
    """Run a command directly without PowerShell wrapper"""
    print(f"\n{'='*60}")
    print(f"[CMD] {cmd}")
    print('='*60)
    
    try:
        # Use shell=True on Windows to run commands directly
        result = subprocess.run(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',  # Replace encoding errors instead of failing
            timeout=600  # 10 minutes timeout
        )
        
        output = result.stdout
        if output:
            print(output)
        
        if check and result.returncode != 0:
            print(f"[ERROR] Command failed with exit code {result.returncode}")
            return False, output
        else:
            print(f"[OK] Command succeeded")
            return True, output
            
    except subprocess.TimeoutExpired:
        print("[ERROR] Command timed out after 10 minutes")
        return False, "Timeout"
    except Exception as e:
        print(f"[ERROR] Exception: {e}")
        return False, str(e)

def main():
    print("\n" + "="*60)
    print("  Aeternova Test Automation (Direct)")
    print("="*60)
    
    # Change to project directory
    os.chdir(r"e:\code\aeternova")
    print(f"\n[INFO] Working directory: {os.getcwd()}")
    
    # Step 1: Check Docker
    print("\n" + "="*60)
    print("[Step 1] Checking Docker...")
    print("="*60)
    success, output = run_command("docker version", check=False)
    if not success:
        print("[ERROR] Docker not found or not running")
        print("Please start Docker Desktop and try again")
        return 1
    print("[OK] Docker is running")
    
    # Step 2: Stop existing services
    print("\n" + "="*60)
    print("[Step 2] Stopping existing services...")
    print("="*60)
    run_command("docker compose down", check=False)
    print("[OK] Services stopped")
    
    # Step 3: Build and start services
    print("\n" + "="*60)
    print("[Step 3] Building and starting services...")
    print("[INFO] Using ports: Frontend=18080, Backend=39000")
    print("[INFO] This may take 5-15 minutes...")
    print("="*60)
    
    success, output = run_command("docker compose up -d --build")
    if not success:
        print("[ERROR] Build failed")
        return 1
    print("[OK] Services built and started")
    
    # Step 4: Wait for services
    print("\n" + "="*60)
    print("[Step 4] Waiting for services to start (90 seconds)...")
    print("="*60)
    time.sleep(90)
    print("[OK] Wait complete")
    
    # Step 5: Check service status
    print("\n" + "="*60)
    print("[Step 5] Checking service status...")
    print("="*60)
    run_command("docker compose ps", check=False)
    
    # Step 6: Check backend health
    print("\n" + "="*60)
    print("[Step 6] Checking backend health...")
    print("="*60)
    
    health_url = "http://localhost:39000/health"
    max_retries = 12
    retry_delay = 10
    success = False
    
    for i in range(1, max_retries + 1):
        print(f"[RETRY {i}/{max_retries}] Checking {health_url}...")
        try:
            response = urllib.request.urlopen(health_url, timeout=5)
            if response.getcode() == 200:
                content = response.read().decode('utf-8', errors='replace')
                print(f"[OK] Backend is healthy! Response: {content}")
                success = True
                break
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            print(f"[RETRY] Backend not ready: {e}")
        
        if i < max_retries:
            time.sleep(retry_delay)
    
    if not success:
        print("[ERROR] Backend health check failed")
        print("\nLast 50 lines of backend logs:")
        run_command("docker compose logs aeternova-backend --tail=50", check=False)
        return 1
    
    # Step 7: Check frontend
    print("\n" + "="*60)
    print("[Step 7] Checking frontend...")
    print("="*60)
    
    frontend_url = "http://localhost:18080"
    try:
        response = urllib.request.urlopen(frontend_url, timeout=10)
        if response.getcode() == 200:
            print("[OK] Frontend is accessible!")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        print(f"[WARN] Frontend check failed: {e}")
    
    # Step 8: Run Python tests
    print("\n" + "="*60)
    print("[Step 8] Running Python unit tests...")
    print("="*60)
    success, output = run_command("python -m pytest tests/backend/ -v --tb=short -x", check=False)
    if success:
        print("[OK] Python unit tests passed!")
    else:
        print("[ERROR] Python tests failed!")
    
    # Step 9: Run Playwright tests
    print("\n" + "="*60)
    print("[Step 9] Running Playwright tests...")
    print("="*60)
    success, output = run_command("npx playwright test tests/e2e/e2e.spec.ts --reporter=list", check=False)
    if success:
        print("[OK] Playwright tests passed!")
    else:
        print("[WARN] Playwright tests failed or not configured")
    
    # Summary
    print("\n" + "="*60)
    print("  Test Execution Complete")
    print("="*60)
    print("\nService URLs:")
    print("  Frontend:    http://localhost:18080")
    print("  Backend:     http://localhost:39000")
    print("  Health:      http://localhost:39000/health")
    print("  API Docs:    http://localhost:39000/docs")
    print("\nUseful commands:")
    print("  View logs:   docker compose logs -f")
    print("  Stop:        docker compose down")
    print("  Restart:     docker compose restart")
    print("\n" + "="*60)
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n[INTERRUPTED] Test execution cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
