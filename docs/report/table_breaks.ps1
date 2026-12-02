# Для кожної таблиці друкує номер першого рядка, що опинився на іншій сторінці, ніж рядок 1 (0 — без розриву).
param([string]$Docx)
$ErrorActionPreference = 'Stop'
$full = (Resolve-Path $Docx).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($full, $false, $true)
    $doc.Repaginate()
    for ($t = 1; $t -le $doc.Tables.Count; $t++) {
        $tbl = $doc.Tables.Item($t)
        $first = $tbl.Rows.Item(1).Range.Information(3)
        $brk = 0
        for ($r = 2; $r -le $tbl.Rows.Count; $r++) {
            if ($tbl.Rows.Item($r).Range.Information(3) -ne $first) { $brk = $r; break }
        }
        Write-Output "$t $brk"
    }
    $doc.Close($false)
} finally {
    $word.Quit()
}
