# Simple setup script for users who already have Python installed
# Does NOT require administrator privileges

Clear-Host

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Stock and Crypto Analyzer - Simple Setup" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = & python --version 2>&1
    if ($pythonVersion -match "Python 3\.([0-9]+)") {
        $majorVersion = [int]$matches[1]
        if ($majorVersion -ge 11) {
            Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
        } else {
            Write-Host "❌ Python $pythonVersion found, but Python 3.11+ is required" -ForegroundColor Red
            Write-Host "Please install Python 3.11+ from https://python.org" -ForegroundColor Yellow
            Read-Host "Press Enter to exit"
            exit 1
        }
    } else {
        Write-Host "❌ Python not found or invalid version" -ForegroundColor Red
        Write-Host "Please install Python 3.11+ from https://python.org" -ForegroundColor Yellow
        Read-Host "Press Enter to exit"
        exit 1
    }
} catch {
    Write-Host "❌ Python not found in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.11+ from https://python.org" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow

if (-not (Test-Path "requirements.txt")) {
    Write-Host "❌ requirements.txt not found in current directory" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Upgrading pip..." -ForegroundColor Yellow
& python -m pip install --upgrade pip --quiet

Write-Host "Installing requirements..." -ForegroundColor Yellow
& python -m pip install -r requirements.txt --quiet

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Dependencies installed successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
    Write-Host "Try running manually: pip install -r requirements.txt" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Verify installation
Write-Host ""
Write-Host "Verifying installation..." -ForegroundColor Yellow

$packages = @("flet", "pandas", "numpy", "yfinance", "plotly")
$allGood = $true

foreach ($package in $packages) {
    try {
        $version = & python -c "import $package; print($package.__version__)" 2>&1
        Write-Host "✅ $package`: $version" -ForegroundColor Green
    } catch {
        Write-Host "❌ $package`: Not installed or error" -ForegroundColor Red
        $allGood = $false
    }
}

if (-not $allGood) {
    Write-Host ""
    Write-Host "⚠️  Some packages may not be installed correctly" -ForegroundColor Yellow
    Write-Host "You can still try running the application: python main.py" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "🎉 SETUP COMPLETED!" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
Write-Host ""
Write-Host "🚀 You can now run the application:" -ForegroundColor Green
Write-Host "   python main.py" -ForegroundColor Cyan
Write-Host ""
Read-Host "Press Enter to exit"
