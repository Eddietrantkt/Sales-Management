[CmdletBinding()]
param(
    [string]$ApiBase = "http://127.0.0.1:8000/api/v1"
)

$ErrorActionPreference = "Stop"

function Invoke-CrmRequest {
    param(
        [Parameter(Mandatory)] [ValidateSet("GET", "POST")] [string]$Method,
        [Parameter(Mandatory)] [string]$Path,
        [object]$Body
    )

    $params = @{ Method = $Method; Uri = "$ApiBase$Path"; ContentType = "application/json" }
    if ($PSBoundParameters.ContainsKey("Body")) {
        $params.Body = $Body | ConvertTo-Json -Depth 6
    }
    return Invoke-RestMethod @params
}

function Get-HttpFailure {
    param([scriptblock]$Action)

    try {
        & $Action
    }
    catch {
        $response = $_.Exception.Response
        if ($null -eq $response) {
            throw
        }

        $statusCode = [int]$response.StatusCode
        if ($null -ne $_.ErrorDetails -and -not [string]::IsNullOrWhiteSpace($_.ErrorDetails.Message)) {
            $rawContent = $_.ErrorDetails.Message
        }
        elseif ($null -ne $response.Content) {
            $rawContent = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        }
        else {
            $reader = [System.IO.StreamReader]::new($response.GetResponseStream())
            $rawContent = $reader.ReadToEnd()
        }
        return [PSCustomObject]@{
            StatusCode = $statusCode
            Body = $rawContent | ConvertFrom-Json
        }
    }

    throw "Expected an HTTP failure, but the request succeeded."
}

function Assert-Equal {
    param(
        [Parameter(Mandatory)]$Actual,
        [Parameter(Mandatory)]$Expected,
        [Parameter(Mandatory)][string]$Message
    )

    if ($Actual -ne $Expected) {
        throw "$Message Expected '$Expected', got '$Actual'."
    }
}

$healthUrl = $ApiBase -replace "/api/v1$", "/health"
try {
    Invoke-RestMethod -Method GET -Uri $healthUrl | Out-Null
}
catch {
    throw "CRM API is not ready at $healthUrl. Start PostgreSQL and FastAPI before running this script."
}

$suffix = "DEMO-$(Get-Date -Format 'yyyyMMddHHmmss')-$([Guid]::NewGuid().ToString('N').Substring(0, 6))"
$baseline = Invoke-CrmRequest -Method GET -Path "/dashboard"

$sale = Invoke-CrmRequest -Method POST -Path "/sales" -Body @{
    name = "Evaluation Sale $suffix"
    email = "$($suffix.ToLower())@example.com"
    status = "active"
}

$dealer = Invoke-CrmRequest -Method POST -Path "/dealers" -Body @{
    sale_id = $sale.id
    code = $suffix
    name = "Evaluation Dealer $suffix"
    status = "active"
    primary_contact = @{
        name = "Evaluation Contact"
        role = "owner"
        email = "contact-$($suffix.ToLower())@example.com"
    }
}

$opportunity = Invoke-CrmRequest -Method POST -Path "/opportunities" -Body @{
    dealer_id = $dealer.id
    title = "Evaluation Opportunity $suffix"
    expected_value = 1000.00
    expected_close_date = (Get-Date).AddDays(30).ToString("yyyy-MM-dd")
}

$afterCreate = Invoke-CrmRequest -Method GET -Path "/dashboard"
Assert-Equal -Actual $afterCreate.open_opportunities -Expected ($baseline.open_opportunities + 1) -Message "Open Opportunity count did not increase."
Assert-Equal -Actual ([decimal]$afterCreate.open_pipeline_value) -Expected (([decimal]$baseline.open_pipeline_value) + 1000) -Message "Open pipeline did not increase."

foreach ($stage in "qualified", "proposal", "negotiation") {
    $opportunity = Invoke-CrmRequest -Method POST -Path "/opportunities/$($opportunity.id)/transition" -Body @{ status = $stage }
}

$opportunity = Invoke-CrmRequest -Method POST -Path "/opportunities/$($opportunity.id)/close-won" -Body @{ actual_value = 950.00 }
$afterWon = Invoke-CrmRequest -Method GET -Path "/dashboard"
Assert-Equal -Actual $afterWon.open_opportunities -Expected $baseline.open_opportunities -Message "Open Opportunity count did not return to baseline after close-won."
Assert-Equal -Actual ([decimal]$afterWon.open_pipeline_value) -Expected ([decimal]$baseline.open_pipeline_value) -Message "Open pipeline did not return to baseline after close-won."
Assert-Equal -Actual ([decimal]$afterWon.actual_won_value) -Expected (([decimal]$baseline.actual_won_value) + 950) -Message "Actual won value did not increase."

$inactiveSale = Invoke-CrmRequest -Method POST -Path "/sales" -Body @{
    name = "Inactive Sale $suffix"
    email = "inactive-$($suffix.ToLower())@example.com"
    status = "inactive"
}

$failure = Get-HttpFailure {
    Invoke-CrmRequest -Method POST -Path "/dealers" -Body @{
        sale_id = $inactiveSale.id
        code = "INVALID-$suffix"
        name = "Rejected Dealer $suffix"
        status = "inactive"
    }
}
Assert-Equal -Actual $failure.StatusCode -Expected 422 -Message "Inactive Sale assignment was not rejected with HTTP 422."
Assert-Equal -Actual $failure.Body.error.code -Expected "business_rule_violation" -Message "Unexpected error code for inactive Sale assignment."

Write-Host "Evaluation demo passed." -ForegroundColor Green
Write-Host "Sale:        $($sale.id)"
Write-Host "Dealer:      $($dealer.id)"
Write-Host "Opportunity: $($opportunity.id)"
Write-Host "Rejected rule: inactive Sale cannot receive a Dealer (HTTP $($failure.StatusCode))."
Write-Host "Demo records are retained because the CRM does not hard-delete business data."
