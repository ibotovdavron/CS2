FROM node:22-alpine AS b
WORKDIR /w
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build
FROM node:22-alpine
WORKDIR /w
ENV NODE_ENV=production HOSTNAME=0.0.0.0
COPY --from=b /w/.next/standalone ./
COPY --from=b /w/.next/static ./.next/static
COPY --from=b /w/public ./public
USER node
CMD ["node","server.js"]
