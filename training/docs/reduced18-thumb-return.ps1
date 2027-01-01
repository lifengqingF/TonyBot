# Run in training with MuJoCo available. Data are created only in a new directory.
param([string]$Destination = "scratch-seat")
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Destination) { throw "Choose an unused output path" }
$cases = @(
    'seat-screen --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3317 --seat stock light loose raw small seat lean over',
    'seat-hi --seed 20311751 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock small edge',
    'seat-lo --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock small edge',
    'seat-fresh --seed 20311861 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 3167 3239 3317 3394 --seat stock small edge',
    'seat-index --seed 20311861 --base reference --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 1 --at 4067 4217 4294 --seat stock small edge',
    'seat-new --seed 20311862 --base stackHi --delay 40 --guard --budget mixed --paths stage2 --inner ssi --links relief --trip-motor 11 --at 0 --seat stock small edge'
)
foreach ($case in $cases) {
    $options = $case.Split(' ')
    $options[0] = Join-Path $Destination $options[0]
    python -m openhand_rl.route_screen @options
    if ($LASTEXITCODE) { throw $case }
}
python -m openhand_rl.seat_report $Destination
if ($LASTEXITCODE) { throw "Report failed" }
