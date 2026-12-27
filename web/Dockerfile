# The web page image. Part 1 builds the pages, part 2 only runs them.
FROM node:22-alpine AS workshop
WORKDIR /srv
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --prefer-offline
COPY . .
# Next.js writes this address into the build. "api" is the name of the API container.
ARG API_URL=http://api:8100
RUN API_URL=$API_URL npm run build

FROM node:22-alpine
WORKDIR /srv
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3100
COPY --from=workshop /srv/.next/standalone ./
COPY --from=workshop /srv/.next/static ./.next/static
USER node
CMD ["node", "server.js"]
