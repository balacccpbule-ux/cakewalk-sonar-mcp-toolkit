<#
.SYNOPSIS
    Scans local BandLab VST Shell Soundbanks to prevent silent cloud-stub tracks
    and detect true sampled MIDI pitch ceilings (avoiding sample-stretch distortion).

.DESCRIPTION
    In Cakewalk Sonar, `search_plugins` lists 200+ BandLab VST Shell instruments,
    but un-downloaded cloud instruments only have empty folders on disk (`0` WAVs)
    and play 100% silently despite reporting `isValid: true, isLoaded: true`.
    Furthermore, pushing an instrument >3-4 semitones above its highest local `.wav`
    sample produces harsh pitch-stretched distortion.

    Run this script BEFORE creating any BandLab VST3 instrument track.
#>
param(
    [string]$SoundbankRoot = "C:\ProgramData\Cakewalk\Plugins\Core\BandLab VST Shell\Soundbanks"
)

if (-not (Test-Path $SoundbankRoot)) {
    Write-Warning "BandLab Soundbanks directory not found at: $SoundbankRoot"
    exit 1
}

$NoteNames = @("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
function ConvertTo-NoteName([int]$Midi) {
    if ($Midi -lt 0 -or $Midi -gt 127) { return "$Midi" }
    $n = $NoteNames[$Midi % 12]
    $oct = [Math]::Floor($Midi / 12) - 1
    return "$n$oct($Midi)"
}

$results = Get-ChildItem -Path $SoundbankRoot -Directory | ForEach-Object {
    $wavs = Get-ChildItem -Path $_.FullName -Recurse -Filter "*.wav" -ErrorAction SilentlyContinue
    if ($wavs -and $wavs.Count -gt 0) {
        $bytes = ($wavs | Measure-Object -Property Length -Sum).Sum
        $mb = [Math]::Round($bytes / 1MB, 2)
        $pitches = @()
        foreach ($w in $wavs) {
            if ($w.BaseName -match '^0*(\d{2,3})[-_]') {
                $p = [int]$Matches[1]
                if ($p -ge 0 -and $p -le 127) { $pitches += $p }
            }
        }
        $minStr = "-"
        $maxStr = "-"
        if ($pitches.Count -gt 0) {
            $minP = ($pitches | Measure-Object -Minimum).Minimum
            $maxP = ($pitches | Measure-Object -Maximum).Maximum
            $minStr = ConvertTo-NoteName $minP
            $maxStr = ConvertTo-NoteName $maxP
        }
        if ($mb -ge 0.2) {
            [PSCustomObject]@{
                Soundbank     = $_.Name
                WavCount      = $wavs.Count
                SizeMB        = $mb
                LowestSample  = $minStr
                HighestSample = $maxStr
            }
        }
    }
} | Sort-Object SizeMB -Descending

$results | Format-Table -AutoSize
