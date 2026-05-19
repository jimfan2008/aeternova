$ErrorActionPreference = "SilentlyContinue"
$OutputEncoding = [System.Text.Encoding]::UTF8

$logFile = "E:\code\aeternova\docker-cert-fix-log.txt"
$workDir = "E:\code\aeternova"

"=== Docker Certificate Fix Script ===" | Out-File -FilePath $logFile -Encoding utf8
"Started at: $(Get-Date)" | Out-File -FilePath $logFile -Append -Encoding utf8
"Working Directory: $workDir" | Out-File -FilePath $logFile -Append -Encoding utf8
"" | Out-File -FilePath $logFile -Append -Encoding utf8

Set-Location $workDir

"=== Step 1: Create Docker certs.d directories ===" | Out-File -FilePath $logFile -Append -Encoding utf8

$dockerCertsDir = "$env:USERPROFILE\.docker\certs.d"
$registryDirs = @("registry-1.docker.io", "docker.m.daocloud.io", "hub-mirror.c.163.com", "mirror.baidubce.com")

foreach ($dir in $registryDirs) {
    $fullPath = Join-Path $dockerCertsDir $dir
    if (-not (Test-Path $fullPath)) {
        New-Item -ItemType Directory -Path $fullPath -Force | Out-Null
        "Created: $fullPath" | Out-File -FilePath $logFile -Append -Encoding utf8
    } else {
        "Exists: $fullPath" | Out-File -FilePath $logFile -Append -Encoding utf8
    }
}

"" | Out-File -FilePath $logFile -Append -Encoding utf8
"=== Step 2: Check tools ===" | Out-File -FilePath $logFile -Append -Encoding utf8

$openssl = Get-Command openssl -ErrorAction SilentlyContinue
if ($openssl) {
    "OpenSSL found: $($openssl.Source)" | Out-File -FilePath $logFile -Append -Encoding utf8
} else {
    "OpenSSL not found" | Out-File -FilePath $logFile -Append -Encoding utf8
}

"" | Out-File -FilePath $logFile -Append -Encoding utf8
"=== Step 3: Use .NET to extract and export certificates ===" | Out-File -FilePath $logFile -Append -Encoding utf8

Add-Type @"
using System;
using System.IO;
using System.Net.Security;
using System.Net.Sockets;
using System.Security.Authentication;
using System.Security.Cryptography.X509Certificates;
using System.Text;

public class CertExporter {
    public static string ExportCerts(string host, string outputPath) {
        try {
            StringBuilder result = new StringBuilder();
            result.AppendLine("Host: " + host);
            
            using (TcpClient client = new TcpClient(host, 443))
            using (SslStream sslStream = new SslStream(client.GetStream(), false, (sender, cert, chain, errors) => true)) {
                sslStream.AuthenticateAsClient(host);
                
                if (sslStream.RemoteCertificate == null) {
                    result.AppendLine("Error: No remote certificate");
                    return result.ToString();
                }
                
                X509Certificate2 remoteCert = new X509Certificate2(sslStream.RemoteCertificate);
                result.AppendLine("Remote cert subject: " + remoteCert.Subject);
                
                X509Chain chain = new X509Chain();
                chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
                chain.ChainPolicy.VerificationFlags = X509VerificationFlags.AllowUnknownCertificateAuthority;
                chain.Build(remoteCert);
                
                result.AppendLine("Chain elements count: " + chain.ChainElements.Count);
                
                if (chain.ChainElements.Count > 0) {
                    for (int i = 0; i < chain.ChainElements.Count; i++) {
                        X509ChainElement element = chain.ChainElements[i];
                        result.AppendLine("[" + i + "] Subject: " + element.Certificate.Subject);
                        result.AppendLine("[" + i + "] Issuer: " + element.Certificate.Issuer);
                        result.AppendLine("[" + i + "] Thumbprint: " + element.Certificate.Thumbprint);
                        
                        if (element.Certificate.Subject == element.Certificate.Issuer) {
                            result.AppendLine("[" + i + "] => SELF-SIGNED (ROOT CA)");
                        }
                    }
                    
                    X509ChainElement rootElement = chain.ChainElements[chain.ChainElements.Count - 1];
                    result.AppendLine("");
                    result.AppendLine("Exporting ROOT CA: " + rootElement.Certificate.Subject);
                    
                    byte[] certBytes = rootElement.Certificate.Export(X509ContentType.Cert);
                    StringBuilder sb = new StringBuilder();
                    sb.AppendLine("-----BEGIN CERTIFICATE-----");
                    sb.AppendLine(Convert.ToBase64String(certBytes, Base64FormattingOptions.InsertLineBreaks));
                    sb.AppendLine("-----END CERTIFICATE-----");
                    
                    string directory = Path.GetDirectoryName(outputPath);
                    if (!Directory.Exists(directory)) {
                        Directory.CreateDirectory(directory);
                    }
                    
                    File.WriteAllText(outputPath, sb.ToString(), Encoding.ASCII);
                    result.AppendLine("Saved to: " + outputPath);
                    result.AppendLine("SUCCESS");
                }
            }
            return result.ToString();
        } catch (Exception ex) {
            return "Error exporting from " + host + ": " + ex.Message + Environment.NewLine + ex.StackTrace;
        }
    }
}
"@

foreach ($registry in $registryDirs) {
    "`n=== Processing: $registry ===" | Out-File -FilePath $logFile -Append -Encoding utf8
    $outputFile = Join-Path (Join-Path $dockerCertsDir $registry) "ca.crt"
    
    try {
        $result = [CertExporter]::ExportCerts($registry, $outputFile)
        $result | Out-File -FilePath $logFile -Append -Encoding utf8
        
        if (Test-Path $outputFile) {
            $content = Get-Content $outputFile -Raw
            "File size: $($content.Length) bytes" | Out-File -FilePath $logFile -Append -Encoding utf8
        }
    } catch {
        "Error: $($_.Exception.Message)" | Out-File -FilePath $logFile -Append -Encoding utf8
        "$($_.ScriptStackTrace)" | Out-File -FilePath $logFile -Append -Encoding utf8
    }
}

"" | Out-File -FilePath $logFile -Append -Encoding utf8
"=== Step 4: Verify generated certificates ===" | Out-File -FilePath $logFile -Append -Encoding utf8

Get-ChildItem $dockerCertsDir -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
    "File: $($_.FullName)" | Out-File -FilePath $logFile -Append -Encoding utf8
    "Size: $($_.Length) bytes" | Out-File -FilePath $logFile -Append -Encoding utf8
    "" | Out-File -FilePath $logFile -Append -Encoding utf8
}

"" | Out-File -FilePath $logFile -Append -Encoding utf8
"=== Step 5: Summary ===" | Out-File -FilePath $logFile -Append -Encoding utf8
"Certificates created at: $dockerCertsDir" | Out-File -FilePath $logFile -Append -Encoding utf8
"Next steps:" | Out-File -FilePath $logFile -Append -Encoding utf8
"1. Restart Docker Desktop (right-click tray icon -> Restart)" | Out-File -FilePath $logFile -Append -Encoding utf8
"2. Run: docker pull hello-world" | Out-File -FilePath $logFile -Append -Encoding utf8
"3. If still failing, manually export CA from Chrome browser:" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - Visit https://registry-1.docker.io/v2/" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - Lock icon -> Certificate -> Certification Path" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - Select top-most (root) certificate" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - View Certificate -> Details -> Copy to File" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - Choose Base-64 encoded X.509 (.CER)" | Out-File -FilePath $logFile -Append -Encoding utf8
"   - Save as: $dockerCertsDir\registry-1.docker.io\ca.crt" | Out-File -FilePath $logFile -Append -Encoding utf8
"" | Out-File -FilePath $logFile -Append -Encoding utf8
"Completed at: $(Get-Date)" | Out-File -FilePath $logFile -Append -Encoding utf8
