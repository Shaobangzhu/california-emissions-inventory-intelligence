#!/bin/sh
set -eu
export VITE_ARCGIS_API_KEY=""
cd apps/web
npm ci
npm run lint
npm run typecheck
npm run test:run
npm run build
