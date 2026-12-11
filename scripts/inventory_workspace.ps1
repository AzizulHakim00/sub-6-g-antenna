<#
.SYNOPSIS
Read-only inventory of research artifacts. Compatible with Windows PowerShell 5.1.
Does not open CST, change projects, or upload anything.
#>
[CmdletBinding()]
param(
    [string]$Root = 'E:\PDG_Research',
    [string]$Output,
    [switch]$IncludeHash
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { throw "Missing workspace: $Root" }
$Root = (Resolve-Path -LiteralPath $Root).Path.TrimEnd('\')
if (-not $Output) {
    $Output = Join-Path ([Environment]::GetFolderPath('MyDocuments')) ("PDG836_inventory_{0}.csv" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
}
$Output = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $Output) { throw "Refusing to overwrite existing inventory: $Output" }
if ($Output.StartsWith($Root + '\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Choose an output outside the research workspace.' }
$skip = @('.venv','.git','__pycache__','node_modules','PDG836_GitSync')
$exts = @('.cst','.s1p','.s2p','.ffs','.ffsv','.csv','.json','.txt','.zip','.py','.ps1','.md','.pdf','.docx','.png','.jpg','.jpeg','.webp','.log','.dat','.sig','.mat','.tsv','.vba','.bas','.m','.xlsx')
$pending = New-Object 'System.Collections.Generic.Stack[string]'
$pending.Push($Root)
$rows = New-Object 'System.Collections.Generic.List[object]'
while ($pending.Count -gt 0) {
    $dir = $pending.Pop()
    foreach ($item in Get-ChildItem -LiteralPath $dir -Force) {
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
        if ($item.PSIsContainer) {
            if ($skip -notcontains $item.Name) { $pending.Push($item.FullName) }
            continue
        }
        if ($exts -notcontains $item.Extension.ToLowerInvariant()) { continue }
        if ($item.Name -match '(?i)(secret|credential|password|license|\.env|token|api.?key)') { continue }
        $hash = ''
        $status = 'not_requested'
        if ($IncludeHash) {
            try { $hash = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant(); $status = 'ok' }
            catch { $status = 'hash_failed' }
        }
        $rows.Add([pscustomobject]@{
            relative_path = $item.FullName.Substring($Root.Length + 1)
            size_bytes = $item.Length
            modified_utc = $item.LastWriteTimeUtc.ToString('o')
            sha256 = $hash
            hash_status = $status
        })
    }
}
if ($rows.Count -eq 0) { throw 'No matching artifacts found.' }
$rows | Sort-Object relative_path | Export-Csv -LiteralPath $Output -NoTypeInformation -Encoding UTF8
Write-Host ("Inventoried {0} files. Private report: {1}" -f $rows.Count,$Output)
Write-Host 'Review for sensitive filenames before uploading. No CST simulation or upload performed.'
