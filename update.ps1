# Regenerate index.html from board-data.json and push if changed.
$ErrorActionPreference = "Stop"
Set-Location "C:\Users\drift\tools\eureka-tft-board"
python generate_board.py board-data.json index.html
git add index.html board-data.json generate_board.py champions.json icons.json icons update.ps1
$diff = git status --porcelain
if ($diff) {
  git commit -m "Update TFT board"
  git push origin main
  Write-Output "pushed"
} else {
  Write-Output "no change"
}
