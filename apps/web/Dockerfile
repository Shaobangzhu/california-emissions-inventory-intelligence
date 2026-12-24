FROM node:22-bookworm-slim AS source
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src

FROM source AS public-builder
RUN VITE_ARCGIS_API_KEY='' npm run build -- --mode public

FROM nginx:stable-alpine AS public
COPY nginx.public.conf /etc/nginx/conf.d/default.conf
COPY --from=public-builder /app/dist/ /srv/site/

FROM source AS builder
RUN VITE_API_BASE_URL=same-origin VITE_ARCGIS_API_KEY='' npm run build

FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist/ /usr/share/nginx/html/
