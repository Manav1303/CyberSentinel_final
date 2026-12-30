FROM node:22-alpine AS build

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .

ARG VITE_API_BASE_URL=http://localhost:8000
ARG REQUIRE_HOSTED_API=false
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN node verify-api-origin.mjs && npm run build

FROM nginx:1.27-alpine AS runtime
COPY nginx-main.conf /etc/nginx/nginx.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
RUN chown -R nginx:nginx /var/cache/nginx
ARG RELEASE_REVISION=unknown
LABEL org.opencontainers.image.revision="${RELEASE_REVISION}"
USER nginx
RUN nginx -t
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
CMD ["nginx", "-g", "daemon off;"]
