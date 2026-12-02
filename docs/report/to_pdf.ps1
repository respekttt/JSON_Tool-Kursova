# Оновлює зміст у записці через Word і зберігає PDF поруч.
param([string]$Docx)
$ErrorActionPreference = 'Stop'
$full = (Resolve-Path $Docx).Path
$pdf = [IO.Path]::ChangeExtension($full, '.pdf')
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($full)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Fields.Update() | Out-Null
    $doc.Save()
    $doc.ExportAsFixedFormat($pdf, 17)
    $pages = $doc.ComputeStatistics(2)
    $doc.Close()
    Write-Output "pages=$pages pdf=$pdf"
} finally {
    $word.Quit()
}
