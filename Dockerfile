# =============================================================================
# The Art of Python — Multi-Stage Production Dockerfile (100% Static Site)
# Stage 1: Build Astro 7 + Expressive Code (<CodeFile>) + Pagefind search index
# Stage 2: Serve static site/dist/ via lightweight nginx:alpine (~50 MB)
# =============================================================================

# --- Stage 1: Static Builder -------------------------------------------------
FROM node:24-slim AS builder

WORKDIR /app

ENV ASTRO_TELEMETRY_DISABLED=1

# Install JS dependencies cleanly for Linux native bindings (layer-cached)
COPY package.json ./
RUN npm install --no-audit --no-fund

# Copy Astro config, verified Python sources (for <CodeFile>), and site source
COPY astro.config.mjs ec.config.mjs tsconfig.json ./
COPY code ./code
COPY site ./site

# Run type check, static Astro 7 build, and Pagefind search indexing
RUN npm run build


# --- Stage 2: Static Web Server (Nginx Alpine) -------------------------------
FROM nginx:1.27-alpine AS runtime

# Azure Container Apps default port (overridable via PORT env var)
ENV PORT=8080

# Remove default Nginx site config and placeholder HTML
RUN rm -rf /etc/nginx/conf.d/default.conf /usr/share/nginx/html/*

# Install envsubst-processed Nginx config template (${PORT} substituted at boot)
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

# Copy only the compiled static site & Pagefind index from Stage 1
COPY --from=builder /app/site/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- "http://127.0.0.1:${PORT}/healthz" >/dev/null 2>&1 || exit 1
