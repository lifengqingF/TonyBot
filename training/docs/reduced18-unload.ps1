# Run in training with the MuJoCo environment activated.
param([string]$Destination = "scratch-unload")
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Destination) { throw "Choose an unused output path" }
$cases = @(
    'unload-dev --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 3317 --seat stock --wave broad --posture relief arc sweep tilt fold',
    'unload-guide --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 3317 3167 --seat stock --wave broad --posture guide tuck slowarc early',
    'unload-pivot --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 3317 3167 3239 --seat stock --wave broad --posture pivot curl glide',
    'unload-match --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock --wave base pair broad --posture relief curl',
    'unload-fresh --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock --wave base pair broad --posture relief curl',
    'unload-check --seed 20312002 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock --wave broad --posture relief curl',
    'unload-index --seed 20312001 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4139 4217 4294 --seat stock --wave broad --posture relief curl'
)
foreach ($case in $cases) {
    $options = $case.Split(' ')
    $options[0] = Join-Path $Destination $options[0]
    python -m openhand_rl.route_screen @options
    if ($LASTEXITCODE) { throw $case }
}
python -m openhand_rl.unload_report $Destination
if ($LASTEXITCODE) { throw "Report failed" }
python -m openhand_rl.unload_compare $Destination
if ($LASTEXITCODE) { throw "Pair audit failed" }
