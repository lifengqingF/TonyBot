# Run in training with the MuJoCo environment active. Use a fresh destination.
param([string]$Destination = "scratch-trip")
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Destination) { throw "Choose an unused output path" }
$cases = @(
    'trip-dev11 --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links single group --trip-motor 11 --at 3170 3240 3320 3390',
    'trip-dev1 --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links single group --trip-motor 1 --at 4070 4140 4220 4290',
    'trip-lift --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links lift --trip-motor 11 --at 3170 3240 3320 3390',
    'trip-raise11 --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links raise --trip-motor 11 --at 3170 3240 3320 3390',
    'trip-raise1 --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links raise --trip-motor 1 --at 4070 4140 4220 4290',
    'trip-fresh20311751-1 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links single group relief --trip-motor 1 --at 0 4067 4139 4217 4294',
    'trip-fresh20311751-11 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links single group relief --trip-motor 11 --at 3167 3239 3317 3394',
    'trip-fresh20311752-1 --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links single group relief --trip-motor 1 --at 0 4067 4139 4217 4294',
    'trip-fresh20311752-11 --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links single group relief --trip-motor 11 --at 3167 3239 3317 3394',
    'trip-delay-1 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links lag split lost --trip-motor 1 --at 4139 4217 --workers 3',
    'trip-delay-11 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links lag split lost --trip-motor 11 --at 3239 3317 --workers 3'
)
foreach ($case in $cases) {
    $options = $case.Split(' ')
    $options[0] = Join-Path $Destination $options[0]
    python -m openhand_rl.route_screen @options
    if ($LASTEXITCODE) { throw $case }
}
python -m openhand_rl.trip_report $Destination
if ($LASTEXITCODE) { throw "Report failed" }
