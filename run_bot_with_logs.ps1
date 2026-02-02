Set-Location "c:\Users\usuario\Documents\2"

# Create output file with UTF-8 encoding
$outfile = "bot_live_output.txt"
"[$(Get-Date)] Starting bot with live logging..." | Out-File $outfile -Append -Encoding UTF8

# Run Python with real-time output
& python main.py 2>&1 | ForEach-Object {
    # Replace problematic characters before writing
    $_ | Out-File $outfile -Append -Encoding UTF8
    Write-Host $_
}