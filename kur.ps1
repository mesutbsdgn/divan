# Divan kurulumu (Windows, PowerShell). Gerekenler: Git for Windows (Git Bash) ya da WSL, Python 3.9+.
#   gh auth login; gh repo clone mesutbsdgn/divan "$HOME\.agents\skills\divan"; & "$HOME\.agents\skills\divan\kur.ps1"   (depo gizli)
$ErrorActionPreference = "Stop"
$hedef = Join-Path $HOME ".agents\skills\divan"
if (-not (Test-Path $hedef)) {
  New-Item -ItemType Directory -Force (Split-Path $hedef) | Out-Null
  git clone https://github.com/mesutbsdgn/divan.git $hedef
} else { git -C $hedef pull --ff-only }
python "$hedef\lib\divan.py" kur
python "$hedef\lib\divan.py" doktor
