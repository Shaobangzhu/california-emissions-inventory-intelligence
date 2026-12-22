#!/bin/sh
set -eu
cd apps/web
npm ci
npm run lint
npm run typecheck
npm run test:run
npm run build
