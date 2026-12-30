$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BuildRoot = Join-Path $RepoRoot ".build\tinyasr"
$ModelsRoot = Join-Path $RepoRoot "models"
$TinyAsrCommit = "c2e03f26442ab2e4b9e14c3919a85eede2f86d84"
$Upstream = "https://github.com/dkaraush/tinyasr.git"

if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Rust/Cargo 1.89+ is required. Install rustup and the Visual Studio C++ Build Tools first."
}
if (-not (Test-Path (Join-Path $BuildRoot ".git"))) {
    New-Item -ItemType Directory -Force -Path (Split-Path $BuildRoot) | Out-Null
    git clone --filter=blob:none --no-checkout $Upstream $BuildRoot
}
Push-Location $BuildRoot
try {
    git sparse-checkout init --cone
    git sparse-checkout set src include
    git fetch origin $TinyAsrCommit
    git checkout --detach $TinyAsrCommit
    $CargoPath = Join-Path $BuildRoot "Cargo.toml"
    $CargoText = Get-Content $CargoPath -Raw
    $CargoText = $CargoText.Replace(
        'crate-type = ["rlib", "staticlib"]',
        'crate-type = ["rlib", "staticlib", "cdylib"]'
    )
    Set-Content -Path $CargoPath -Value $CargoText -Encoding UTF8
    cargo build --release --features c-api
} finally {
    Pop-Location
}

New-Item -ItemType Directory -Force -Path $ModelsRoot | Out-Null
function Expand-GzipFile([string]$Source, [string]$Destination) {
    $InputStream = [System.IO.File]::OpenRead($Source)
    try {
        $GzipStream = New-Object System.IO.Compression.GzipStream(
            $InputStream,
            [System.IO.Compression.CompressionMode]::Decompress
        )
        try {
            $OutputStream = [System.IO.File]::Create($Destination)
            try { $GzipStream.CopyTo($OutputStream) } finally { $OutputStream.Dispose() }
        } finally { $GzipStream.Dispose() }
    } finally { $InputStream.Dispose() }
}

$BaseUrl = "https://raw.githubusercontent.com/dkaraush/tinyasr/$TinyAsrCommit/models"
foreach ($Name in @("vi.tzf", "silero_vad.onnx")) {
    $Compressed = Join-Path $ModelsRoot "$Name.gz"
    $Target = Join-Path $ModelsRoot $Name
    if (-not (Test-Path $Target)) {
        Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/$Name.gz" -OutFile $Compressed
        Expand-GzipFile $Compressed $Target
        Remove-Item $Compressed
    }
}

$Library = Join-Path $BuildRoot "target\release\tinyasr.dll"
if (-not (Test-Path $Library)) {
    $Library = Join-Path $BuildRoot "target\release\libtinyasr.dll"
}
if (-not (Test-Path $Library)) {
    throw "TinyASR DLL not found under target\release. Check Cargo build output."
}

Write-Host "TinyASR setup complete."
Write-Host "TINYASR_LIBRARY_PATH=$Library"
Write-Host "TINYASR_MODEL_PATH=$(Join-Path $ModelsRoot 'vi.tzf')"
Write-Host "TINYASR_VAD_PATH=$(Join-Path $ModelsRoot 'silero_vad.onnx')"
Write-Host "Set ASR_BACKEND=tinyasr and copy the paths above into your .env."
