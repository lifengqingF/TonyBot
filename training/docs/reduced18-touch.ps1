# Use the MuJoCo virtual environment from training.
param([string]$Destination = "scratch-touch")
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Destination) { throw "Choose an unused output path" }
$cases = @(
    'touch-dev --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base soft wide share index deep',
    'touch-20311751 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-20311752 --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-20311901 --seed 20311901 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-20311902 --seed 20311902 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-20311903 --seed 20311903 --base stackLo --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-20311904 --seed 20311904 --base reference --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock --wave base pair broad',
    'touch-trip20311751-11 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 3167 3239 3317 3394 --seat stock --wave base pair broad',
    'touch-trip20311751-1 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4139 4217 4294 --seat stock --wave base pair',
    'touch-trip20311901-11 --seed 20311901 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 3167 3239 3317 3394 --seat stock --wave base pair broad',
    'touch-trip20311901-1 --seed 20311901 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4139 4217 4294 --seat stock --wave base pair',
    'touch-btrip20311751-1 --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4139 4217 4294 --seat stock --wave broad',
    'touch-btrip20311901-1 --seed 20311901 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4139 4217 4294 --seat stock --wave broad'
)
foreach ($case in $cases) {
    $options = $case.Split(' ')
    $options[0] = Join-Path $Destination $options[0]
    python -m openhand_rl.route_screen @options
    if ($LASTEXITCODE) { throw $case }
}
python -m openhand_rl.touch_report $Destination
if ($LASTEXITCODE) { throw "Report failed" }
