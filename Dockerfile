# =============================================
# Stage 1: Build Frontend
# =============================================
FROM node:18-alpine AS frontend-builder

WORKDIR /build/frontend

# Copy frontend package files
COPY frontend/package.json frontend/package-lock.json frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ ./src/
COPY frontend/index.html ./

# Clear any cached node_modules and install dependencies
# Using --legacy-peer-deps to handle potential peer dependency issues
RUN rm -rf node_modules 2>/dev/null || true && \
    npm install --legacy-peer-deps --no-audit --no-fund && \
    npm run build

# =============================================
# Stage 2: Production Backend + Nginx
# =============================================
FROM python:3.11-slim-bookworm

LABEL maintainer="Aeternova Team"
LABEL description="Aeternova - AI-native Enterprise Management System"

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PYTHONPATH=/app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    wget \
    ca-certificates \
    build-essential \
    nginx \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir fastapi aiofiles python-multipart requests jinja2 websockets

# Copy application code
COPY backend/ /app/backend

# Copy built frontend
COPY --from=frontend-builder /build/frontend/dist /app/frontend_dist

# Copy nginx config
COPY nginx.conf /etc/nginx/nginx.conf

# Create dirs
RUN mkdir -p /app/logs /app/data /app/uploads /app/backups && \
    chmod +x $(which python)

# Copy supervisor config
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

EXPOSE 80
EXPOSE 39000
EXPOSE 8765

CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]