#!/bin/bash

# Cleanup script for compiled files, cache directories, and build artifacts
# Handles permission issues by using sudo when needed

echo "🧹 Cleaning up compiled files and cache directories..."

# Function to safely remove with sudo fallback
safe_remove() {
    local path="$1"
    if [ -e "$path" ]; then
        rm -rf "$path" 2>/dev/null || sudo rm -rf "$path"
    fi
}

# Python: Delete all __pycache__ directories and *.pyc files
echo "Cleaning Python cache files..."
find . -type d -name "__pycache__" | while read -r dir; do
    safe_remove "$dir"
done

find . -type f -name "*.pyc" -delete 2>/dev/null || find . -type f -name "*.pyc" -exec sudo rm -f {} \;
find . -type f -name "*.pyo" -delete 2>/dev/null || find . -type f -name "*.pyo" -exec sudo rm -f {} \;

# Python: pytest and mypy cache
echo "Cleaning pytest and mypy cache..."
find . -type d -name ".pytest_cache" | while read -r dir; do
    safe_remove "$dir"
done

find . -type d -name ".mypy_cache" | while read -r dir; do
    safe_remove "$dir"
done

# Python: egg-info directories
echo "Cleaning Python egg-info..."
find . -type d -name "*.egg-info" | while read -r dir; do
    safe_remove "$dir"
done

# Frontend: Build artifacts (dist, build directories - NOT node_modules)
echo "Cleaning frontend build artifacts..."
if [ -d "./frontend/web/dist" ]; then
    safe_remove "./frontend/web/dist"
fi

if [ -d "./frontend/web/build" ]; then
    safe_remove "./frontend/web/build"
fi

# Frontend: Cache directories
echo "Cleaning frontend cache..."
find ./frontend -type d -name ".cache" 2>/dev/null | while read -r dir; do
    safe_remove "$dir"
done

find ./frontend -type d -name ".turbo" 2>/dev/null | while read -r dir; do
    safe_remove "$dir"
done

find ./frontend -type d -name ".next" 2>/dev/null | while read -r dir; do
    safe_remove "$dir"
done

find ./frontend -type d -name ".vite" 2>/dev/null | while read -r dir; do
    safe_remove "$dir"
done

# Documentation: Build artifacts
echo "Cleaning documentation build artifacts..."
if [ -d "./documentation/site" ]; then
    safe_remove "./documentation/site"
fi

# General: OS and editor cache files
echo "Cleaning OS and editor cache files..."
find . -type f -name ".DS_Store" -delete 2>/dev/null
find . -type f -name "Thumbs.db" -delete 2>/dev/null

# IDE: IntelliJ IDEA folders
echo "Cleaning IDE cache folders..."
find . -type d -name ".idea" | while read -r dir; do
    safe_remove "$dir"
done

echo "✅ Cleanup complete!"

# Note: This script does NOT delete:
# - node_modules (use: rm -rf frontend/web/node_modules)
# - Python virtual environments (venv, .venv)
# - Docker volumes or containers
