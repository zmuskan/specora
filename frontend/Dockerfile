ARG NODE_IMAGE=node:22-slim

FROM ${NODE_IMAGE} AS build
WORKDIR /srv/frontend
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM ${NODE_IMAGE}
WORKDIR /srv/frontend
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
# The postbuild step has already put the static files inside the standalone folder.
COPY --from=build --chown=node:node /srv/frontend/.next/standalone ./
USER node
EXPOSE 3000
CMD ["node", "server.js"]
