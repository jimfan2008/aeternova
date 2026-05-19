#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import ssl
import socket
import subprocess
from pathlib import Path
from datetime import datetime

LOG_FILE = r"E:\code\aeternova\docker-cert-fix-log.txt"
WORK_DIR = r"E:\code\aeternova"

def log(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(str(msg) + "\n")
    print(msg)

def main():
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    
    log("=" * 50)
    log("Docker Certificate Fix Script - Python Version")
    log(f"Started at: {datetime.now()}")
    log(f"Working Directory: {WORK_DIR}")
    log("=" * 50)
    
    os.chdir(WORK_DIR)
    
    docker_certs_dir = os.path.join(os.environ.get("USERPROFILE", "."), ".docker", "certs.d")
    registry_dirs = [
        "registry-1.docker.io",
        "docker.m.daocloud.io",
        "hub-mirror.c.163.com",
        "mirror.baidubce.com"
    ]
    
    log("\n[Step 1] Creating Docker certs.d directories")
    for reg in registry_dirs:
        full_path = os.path.join(docker_certs_dir, reg)
        os.makedirs(full_path, exist_ok=True)
        log(f"  {full_path}")
    
    log("\n[Step 2] Extracting certificates from registries")
    
    for registry in registry_dirs:
        log(f"\n--- Processing: {registry} ---")
        output_file = os.path.join(docker_certs_dir, registry, "ca.crt")
        
        try:
            log(f"  Connecting to {registry}:443...")
            
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            with socket.create_connection((registry, 443), timeout=30) as sock:
                with context.wrap_socket(sock, server_hostname=registry) as ssock:
                    cert = ssock.getpeercert(True)
                    if cert:
                        log(f"  Got certificate, len={len(cert)} bytes")
                        
                        peer_cert = ssock.getpeercert()
                        if peer_cert:
                            log(f"  Subject: {peer_cert.get('subject')}")
                            log(f"  Issuer: {peer_cert.get('issuer')}")
                        
                        import base64
                        pem_lines = ["-----BEGIN CERTIFICATE-----"]
                        b64 = base64.b64encode(cert).decode('ascii')
                        for i in range(0, len(b64), 64):
                            pem_lines.append(b64[i:i+64])
                        pem_lines.append("-----END CERTIFICATE-----")
                        
                        with open(output_file, "w") as f:
                            f.write("\n".join(pem_lines) + "\n")
                        
                        log(f"  Saved to: {output_file}")
                        log(f"  SUCCESS - Certificate extracted")
                    else:
                        log(f"  ERROR: No certificate received")
        except Exception as e:
            log(f"  ERROR: {e}")
            import traceback
            log(f"  {traceback.format_exc()}")
    
    log("\n" + "=" * 50)
    log("[Step 3] Summary")
    log("=" * 50)
    
    total_files = 0
    for reg in registry_dirs:
        cert_file = os.path.join(docker_certs_dir, reg, "ca.crt")
        if os.path.exists(cert_file):
            size = os.path.getsize(cert_file)
            log(f"  ✓ {reg}: {cert_file} ({size} bytes)")
            total_files += 1
        else:
            log(f"  ✗ {reg}: No certificate file")
    
    log(f"\nTotal certificates created: {total_files}/{len(registry_dirs)}")
    
    log("\n" + "=" * 50)
    log("[Step 4] Next Steps")
    log("=" * 50)
    log("1. Restart Docker Desktop (right-click tray icon -> Restart)")
    log("2. Test with: docker pull hello-world")
    log("3. If still failing, manually export from Chrome:")
    log("   - Visit https://registry-1.docker.io/v2/")
    log("   - Click lock icon -> Certificate -> Certification Path")
    log("   - Select top-most (root) certificate")
    log("   - View Certificate -> Details -> Copy to File")
    log("   - Choose Base-64 encoded X.509 (.CER)")
    log(f"   - Save as: {os.path.join(docker_certs_dir, 'registry-1.docker.io', 'ca.crt')}")
    
    log(f"\nCompleted at: {datetime.now()}")
    log("\nLog file: " + LOG_FILE)

if __name__ == "__main__":
    main()
