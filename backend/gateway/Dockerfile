FROM nginx:1.27-alpine
COPY default.conf.template /etc/nginx/templates/default.conf.template
# Defaults suit docker compose; Railway overrides RESOLVER and SERVICE_HOST_SUFFIX.
ENV PORT=80 RESOLVER=127.0.0.11 SERVICE_HOST_SUFFIX=""
