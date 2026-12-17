$ErrorActionPreference = 'Stop'
$root = 'D:\projekty'
$log = Join-Path $root 'github-auto-sync.log'
while ($true) {
    Start-Sleep -Seconds 60
    try {
        git -c safe.directory=$root -C $root add -A
        if ($LASTEXITCODE -ne 0) { throw 'git add failed' }
        git -c safe.directory=$root -C $root diff --cached --quiet
        $diffCode = $LASTEXITCODE
        if ($diffCode -eq 1) {
            git -c safe.directory=$root -C $root commit -m ("Auto-sync " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
            if ($LASTEXITCODE -ne 0) { throw 'git commit failed' }
        } elseif ($diffCode -gt 1) { throw 'git diff failed' }
        git -c safe.directory=$root -C $root push origin main
        if ($LASTEXITCODE -ne 0) { throw 'git push failed' }
    } catch {
        Add-Content -LiteralPath $log -Value ("{0} {1}" -f (Get-Date -Format s), $_.Exception.Message)
    }
}
