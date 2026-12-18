param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'BehzadGames.exe'
$hash = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($exe.ToLowerInvariant()))).Replace('-','').Substring(0,16)
$rules = @(@{Name="BehzadGames-$hash-TCP";Protocol='TCP';LocalPort='38765'}, @{Name="BehzadGames-$hash-UDP";Protocol='UDP';LocalPort=@('38764','38765')})
foreach($rule in $rules) {
    Get-NetFirewallRule -Name $rule.Name -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction Stop
}
if (!$Remove) {
    if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'BehzadGames.exe not found' }
    foreach($rule in $rules) {
        New-NetFirewallRule @rule -DisplayName $rule.Name -Direction Inbound -Action Allow -Profile Private -RemoteAddress LocalSubnet -Program $exe -EdgeTraversalPolicy Block | Out-Null
    }
}
