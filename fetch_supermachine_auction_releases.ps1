param(
    [Parameter(Mandatory)][string]$Destination,
    [ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$Start = '2022-10-01',
    [ValidatePattern('^\d{4}-\d{2}-\d{2}$')][string]$End = '2023-04-30'
)

$target = New-Item -ItemType Directory -Path $Destination -Force
$origin = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query'
$fields = 'cusip,auction_date,security_term,security_type,cash_management_bill_cmb,pdf_filenm_comp_results'
$query = "$origin`?fields=$fields&filter=auction_date:gte:$Start,auction_date:lte:$End,security_type:eq:Bill&page%5Bsize%5D=1000"
$catalogue = Join-Path $target.FullName 'catalogue.json'
curl.exe --fail --silent --show-error --retry 2 --max-time 45 --output $catalogue $query
if ($LASTEXITCODE -ne 0) { throw "Treasury catalogue request failed with code $LASTEXITCODE" }
$metadata = Get-Content -Raw -LiteralPath $catalogue | ConvertFrom-Json
if ($metadata.links.next) { throw 'The auction catalogue is incomplete. Resolve pagination before continuing.' }

$releases = @($metadata.data | Where-Object {
    $_.cash_management_bill_cmb -eq 'No' -and
    $_.security_term -in @('4-Week','8-Week','13-Week','17-Week','26-Week','52-Week')
} | Select-Object -ExpandProperty pdf_filenm_comp_results -Unique)
if (-not $releases -or ($releases | Where-Object { $_ -notmatch '^R_\d{8}_\d+\.pdf$' })) {
    throw 'Unexpected or missing original result filename.'
}
$directory = $target.FullName
$releases | ForEach-Object -Parallel {
    $filename = $_
    $year = $filename.Substring(2, 4)
    $local = Join-Path $using:directory $filename
    if (-not (Test-Path -LiteralPath $local)) {
        $url = "https://www.treasurydirect.gov/instit/annceresult/press/preanre/$year/$filename"
        curl.exe --fail --silent --show-error --retry 2 --max-time 30 --output "$local.part" $url
        if ($LASTEXITCODE -ne 0) { throw "Original release unavailable: $filename" }
        Move-Item -LiteralPath "$local.part" -Destination $local
    }
} -ThrottleLimit 6
$missing = @($releases | Where-Object { -not (Test-Path -LiteralPath (Join-Path $directory $_)) })
if ($missing) { throw "Missing $($missing.Count) original result PDFs." }
Write-Output "$($releases.Count) original result PDF filenames in the selected catalogue."
