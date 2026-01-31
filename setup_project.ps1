# setup_project.ps1

# Define the root directory (current directory)
$root = Get-Location

# --- Helper Function to Create File ---
function New-File {
    param (
        [string]$Path,
        [string]$Content = ""
    )
    $parent = Split-Path -Path $Path -Parent
    if (-not (Test-Path -Path $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
        Write-Host "Created directory: $parent" -ForegroundColor Cyan
    }
    if (-not (Test-Path -Path $Path)) {
        New-Item -ItemType File -Path $Path -Value $Content -Force | Out-Null
        Write-Host "Created file: $Path" -ForegroundColor Green
    } else {
        Write-Host "File already exists: $Path" -ForegroundColor Yellow
    }
}

# --- Helper Function to Create Directory ---
function New-Dir {
    param (
        [string]$Path
    )
    if (-not (Test-Path -Path $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
        Write-Host "Created directory: $Path" -ForegroundColor Cyan
    } else {
        Write-Host "Directory already exists: $Path" -ForegroundColor Yellow
    }
}

Write-Host "Starting Project Scaffold Setup..." -ForegroundColor Magenta

# --- Backend Structure ---
New-Dir "$root/backend"
New-Dir "$root/backend/engine"
New-Dir "$root/backend/api"
New-Dir "$root/backend/models"
New-Dir "$root/backend/scripts"
New-Dir "$root/backend/tests"

# Backend Files
New-File "$root/backend/__init__.py" "# Root package"
New-File "$root/backend/requirements.txt" "# Python dependencies"
New-File "$root/backend/.env.example" "# Example environment variables"
New-File "$root/backend/Dockerfile" "# Docker configuration for backend"
New-File "$root/backend/README.md" "# Backend documentation"

# Engine Files
New-File "$root/backend/engine/__init__.py" "# Engine package"
New-File "$root/backend/engine/detector.py" "# YOLOv8 detection logic placeholder"

# API Files
New-File "$root/backend/api/__init__.py" "# API package"
New-File "$root/backend/api/app.py" "# FastAPI application placeholder"

# Models Files
New-File "$root/backend/models/__init__.py" "# Data models package"

# --- Frontend Structure ---
New-Dir "$root/frontend"
New-Dir "$root/frontend/src"
New-Dir "$root/frontend/public"

# Frontend Files
New-File "$root/frontend/package.json" "{}"
New-File "$root/frontend/vite.config.ts" "// Vite configuration"
New-File "$root/frontend/tsconfig.json" "// TypeScript configuration"
New-File "$root/frontend/README.md" "# Frontend documentation"

# Frontend Src Files
New-File "$root/frontend/src/App.tsx" "// Main React component placeholder"
New-File "$root/frontend/src/main.tsx" "// React entry point placeholder"

# --- Infra Structure ---
New-Dir "$root/infra"
New-Dir "$root/infra/.github/workflows"

# Infra Files
New-File "$root/infra/.gitignore" "# Git ignore rules"
New-File "$root/infra/.github/workflows/ci.yml" "# CI/CD workflow stub"

Write-Host "Project Scaffold Completed!" -ForegroundColor Magenta
