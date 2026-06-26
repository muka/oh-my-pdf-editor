FROM node:22-slim AS build

RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app

COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY . .
RUN pnpm build


FROM node:22-slim

RUN groupadd --system app && useradd --system --gid app app

WORKDIR /app

COPY --from=build --chown=app:app /app/build ./build
COPY --from=build --chown=app:app /app/package.json ./

RUN corepack enable && corepack prepare pnpm@latest --activate
COPY --from=build /app/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile --prod

ENV NODE_ENV=production
ENV ORIGIN=http://localhost:3000
ENV PUBLIC_API_URL=http://backend:8000

USER app

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD ["node", "-e", "fetch('http://localhost:3000').then(r => { if (!r.ok) process.exit(1) })"]

CMD ["node", "build"]
