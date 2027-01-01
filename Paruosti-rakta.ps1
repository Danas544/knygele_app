# Paruosia USB atmintuka "Knygeles" kopijai internete: patikrina GitHub rakta ir iraso knygele-raktas.txt.
# Raktas siunciamas tik i api.github.com ir irasomas tik i pasirinkta atmintuka.
param([Parameter(Mandatory)][string]$Saugykla, [string]$Diskas)
$ErrorActionPreference = 'Stop'
if ($Saugykla -notmatch '^[\w.-]+/[\w.-]+$') { Write-Host 'Saugykla turi buti tokia: vardas/saugykla' -ForegroundColor Red; exit 1 }
if ($Diskas) { $Diskas = $Diskas.Substring(0, 1) + ':' } else {
  $usb = @(Get-Volume | Where-Object { $_.DriveType -eq 'Removable' -and $_.DriveLetter -and $_.Size -gt 0 })
  if ($usb.Count -eq 0) { Write-Host 'USB atmintuko nerandu. Ikisk ji ir paleisk dar karta.' -ForegroundColor Red; exit 1 }
  if ($usb.Count -gt 1) { Write-Host "Rasti keli atmintukai: $($usb.DriveLetter -join ', '). Palik viena." -ForegroundColor Red; exit 1 }
  $Diskas = "$($usb[0].DriveLetter):"
}
$s = Read-Host 'Iklijuok GitHub rakta (raidziu nesimatys) ir spausk Enter' -AsSecureString
$raktas = [System.Net.NetworkCredential]::new('', $s).Password.Trim()
if ($raktas -notmatch '^github_pat_\w{30,}$') { Write-Host 'Tai ne tas raktas: jis turi prasideti github_pat_ (Fine-grained token).' -ForegroundColor Red; exit 1 }
$h = @{ Authorization = "Bearer $raktas"; 'User-Agent' = 'knygele' }
try { $r = Invoke-RestMethod "https://api.github.com/repos/$Saugykla" -Headers $h }
catch {
  $k = [int]$_.Exception.Response.StatusCode
  Write-Host $(if ($k -eq 401) { 'GitHub nepriima rakto. Nukopijuok ji is naujo.' } elseif ($k) { "Raktas nemato saugyklos $Saugykla. Kurdamas ji pasirink butent sia saugykla." } else { 'Nepavyko pasiekti GitHub. Patikrink interneta.' }) -ForegroundColor Red
  exit 1
}
if (-not $r.private) { Write-Host 'Saugykla viesa. Padaryk ja privacia (Private), kitaip irasus matys visi.' -ForegroundColor Red; exit 1 }
[IO.File]::WriteAllText("$Diskas\knygele-raktas.txt", "saugykla = $Saugykla`r`nraktas = $raktas`r`n")
Write-Host "Paruosta: $Diskas\knygele-raktas.txt" -ForegroundColor Green
Write-Host 'Ar raktas leidzia rasyti, cia nepatikrinama: jam reikia Contents: Read and write.'
Write-Host 'Automobilyje: Knygele > Nustatymai > Kopija internete, ikisk USB. Kai parasys, kad issaugota, faila is USB istrink.'
