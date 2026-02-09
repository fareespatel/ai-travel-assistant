#!/usr/bin/env bash
set -e

# Wait for MongoDB
if [ -n "$MONGODB_URI" ]; then
    echo "Waiting for MongoDB..."
    until python -c "
import pymongo
try:
    c = pymongo.MongoClient('$MONGODB_URI', serverSelectionTimeoutMS=2000)
    c.admin.command('ping')
    exit(0)
except Exception:
    exit(1)
" 2>/dev/null; do
        sleep 2
        echo "  MongoDB not ready, retrying..."
    done
    echo "MongoDB is ready."
fi

# Wait for Ollama
if [ "$LLM_PROVIDER" = "ollama" ]; then
    OLLAMA_URL="${OLLAMA_BASE_URL:-http://ollama:11434}"
    echo "Waiting for Ollama at ${OLLAMA_URL}..."
    until curl -sf "${OLLAMA_URL}/api/tags" > /dev/null 2>&1; do
        sleep 2
        echo "  Ollama not ready, retrying..."
    done
    echo "Ollama is ready."
fi

exec "$@"
