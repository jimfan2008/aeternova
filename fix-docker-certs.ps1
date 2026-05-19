$ErrorActionPreference = "Stop"

$dockerCertsDir = "$env:USERPROFILE\.docker\certs.d"
$registryDirs = @("registry-1.docker.io", "docker.m.daocloud.io", "hub-mirror.c.163.com")

Write-Host "=== Creating Docker certs.d directories ===" -ForegroundColor Cyan
foreach ($dir in $registryDirs) {
    $fullPath = Join-Path $dockerCertsDir $dir
    if (-not (Test-Path $fullPath)) {
        New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        Write-Host "Created: $fullPath" -ForegroundColor Green
    } else {
        Write-Host "Exists: $fullPath" -ForegroundColor Yellow
    }
}

Write-Host "`n=== Checking for available tools ===" -ForegroundColor Cyan
$openssl = Get-Command openssl -ErrorAction SilentlyContinue
if ($openssl) {
    Write-Host "OpenSSL found: $($openssl.Source)" -ForegroundColor Green
    
    Write-Host "`n=== Extracting CA certificates ===" -ForegroundColor Cyan
    foreach ($registry in $registryDirs) {
        Write-Host "`nExtracting from: $registry" -ForegroundColor Yellow
        
        $outputFile = Join-Path (Join-Path $dockerCertsDir $registry) "ca.crt"
        
        try {
            $certs = & openssl s_client -connect "$registry`:443" -showcerts 2>$null
            if ($certs) {
                $certContent = $certs | Out-String
                $certMatches = [regex]::Matches($certContent, '-----BEGIN CERTIFICATE-----[\s\S]*?-----END CERTIFICATE-----')
                
                if ($certMatches.Count -gt 0) {
                    $lastCert = $certMatches[$certMatches.Count - 1].Value
                    $lastCert | Set-Content -Path $outputFile -Encoding ASCII
                    Write-Host "  Saved last certificate (possible root CA) to: $outputFile" -ForegroundColor Green
                    
                    Write-Host "  Certificate info:" -ForegroundColor Gray
                    $certInfo = & openssl x509 -in $outputFile -noout -subject -issuer 2>$null
                    Write-Host "    $certInfo" -ForegroundColor Gray
                }
            }
        } catch {
            Write-Host "  Failed: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
} else {
    Write-Host "OpenSSL not found" -ForegroundColor Yellow
    
    Write-Host "`n=== Alternative: Export certificates using .NET ===" -ForegroundColor Cyan
    Add-Type @"
    using System;
    using System.Net.Security;
    using System.Net.Sockets;
    using System.Security.Authentication;
    using System.Security.Cryptography.X509Certificates;
    using System.Text;
    
    public class CertExporter {
        public static void ExportCerts(string host, string outputPath) {
            try {
                using (TcpClient client = new TcpClient(host, 443))
                using (SslStream sslStream = new SslStream(client.GetStream(), false, (sender, cert, chain, errors) => true)) {
                    sslStream.AuthenticateAsClient(host);
                    
                    X509Certificate2 remoteCert = new X509Certificate2(sslStream.RemoteCertificate);
                    
                    X509Chain chain = new X509Chain();
                    chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
                    chain.Build(remoteCert);
                    
                    if (chain.ChainElements.Count > 0) {
                        X509ChainElement rootElement = chain.ChainElements[chain.ChainElements.Count - 1];
                        byte[] certBytes = rootElement.Certificate.Export(X509ContentType.Cert);
                        StringBuilder sb = new StringBuilder();
                        sb.AppendLine("-----BEGIN CERTIFICATE-----");
                        sb.AppendLine(Convert.ToBase64String(certBytes, Base64FormattingOptions.InsertLineBreaks));
                        sb.AppendLine("-----END CERTIFICATE-----");
                        System.IO.File.WriteAllText(outputPath, sb.ToString());
                        Console.WriteLine("  Root CA exported: " + rootElement.Certificate.Subject);
                    }
                }
            } catch (Exception ex) {
                Console.WriteLine("  Error: " + ex.Message);
            }
        }
    }
"@

    foreach ($registry in $registryDirs) {
        Write-Host "`nExtracting from: $registry" -ForegroundColor Yellow
        $outputFile = Join-Path (Join-Path $dockerCertsDir $registry) "ca.crt"
        
        try {
            [CertExporter]::ExportCerts($registry, $outputFile)
            if (Test-Path $outputFile) {
                Write-Host "  Saved to: $outputFile" -ForegroundColor Green
            }
        } catch {
            Write-Host "  Failed: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

Write-Host "`n=== Summary ===" -ForegroundColor Cyan
Get-ChildItem $dockerCertsDir -Recurse -File | ForEach-Object {
    Write-Host "  $($_.FullName)" -ForegroundColor Green
}

Write-Host "`n=== Next steps ===" -ForegroundColor Yellow
Write-Host "1. Restart Docker Desktop (right-click tray icon -> Restart)"
Write-Host "2. Run: docker pull hello-world"
Write-Host "3. If still failing, manually export CA from browser:"
Write-Host "   - Chrome: https://registry-1.docker.io/v2/ -> lock icon -> Certificate"
Write-Host "   - Export root CA (highest level) as Base64"
Write-Host "   - Save to: $dockerCertsDir\registry-1.docker.io\ca.crt"
