# Golem workbench — one image that serves the API and the built UI from a single origin.
# Stage 1 builds the React/Vite frontend; stage 2 runs the FastAPI app and serves that build.
#
#   docker build -t golem-workbench .
#   docker run -p 8000:8000 golem-workbench                 # open dev mode (no auth)
#   docker run -p 8000:8000 -e GOLEM_API_KEYS="k:acme" golem-workbench   # enforce auth
#
# The sqlite store lives at engine/data/golem.db inside the container (ephemeral). For a persistent
# store, set GOLEM_DATABASE_URL to a mounted path. Practice claims only — no real policyholder data.

FROM node:22-alpine AS web
WORKDIR /web
COPY engine/web/package.json engine/web/package-lock.json ./
RUN npm ci
COPY engine/web/ ./
RUN npm run build

FROM python:3.12-slim AS app
WORKDIR /app/engine
# Install the engine with its web extra. Editable + run from source, so the packaged data
# (rules, forms, the practice claims) resolves by path at runtime.
COPY engine/ ./
RUN pip install --no-cache-dir -e ".[web,crypto]"
# Drop in the frontend build; the app serves it from engine/web/dist by default.
COPY --from=web /web/dist ./web/dist
ENV GOLEM_LOG_FORMAT=json
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "golem.web.app:app", "--host", "0.0.0.0", "--port", "8000"]
