# From training with MuJoCo active. Historical intermediate variants are rerun
# on the final isolated clock implementation. Original raw data remain archived.
param([string]$Destination = "scratch-cadence")
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Destination) { throw "Choose an unused output path" }
$cases = @(
    'clock-20311903 --seed 20311903 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair tempo mild',
    'clock-20311751 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair tempo mild',
    'clock-20312001 --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair tempo mild',
    'clock-20311904 --seed 20311904 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair tempo mild',
    'clock-fit-20311903 --seed 20311903 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave phase',
    'clock-fit-20311751 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave phase',
    'clock-fit-20312001 --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave phase',
    'clock-fit-20311904 --seed 20311904 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave phase',
    'clock-final-20311903 --seed 20311903 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-final-20311751 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-final-20312001 --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-final-20311904 --seed 20311904 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-frozen-20311903 --seed 20311903 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-frozen-20311751 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-frozen-20312001 --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-frozen-20311904 --seed 20311904 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave follow',
    'clock-20312110 --seed 20312110 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312111 --seed 20312111 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312112 --seed 20312112 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312113 --seed 20312113 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312114 --seed 20312114 --base stackHi --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312115 --seed 20312115 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312116 --seed 20312116 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'clock-20312117 --seed 20312117 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair follow',
    'unload-rail --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3317 --seat stock --wave broad --posture relief curl --rail'
)
foreach ($case in $cases) {
    $options = $case.Split(' ')
    $options[0] = Join-Path $Destination $options[0]
    python -m openhand_rl.route_screen @options
    if ($LASTEXITCODE) { throw $case }
}
python -m openhand_rl.cadence_report $Destination
if ($LASTEXITCODE) { throw "Report failed" }
python -m openhand_rl.rail_probe $Destination
if ($LASTEXITCODE) { throw "Rail probe failed" }
