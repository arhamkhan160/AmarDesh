FROM nginx:1.27-alpine
COPY default.conf.template /etc/nginx/templates/default.conf.template
# Defaults suit docker compose + Vite dev; Render overrides *_UPSTREAM and CORS_ORIGIN (render.yaml).
ENV PORT=80 NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 CORS_ORIGIN=http://localhost:5173 \
    ISSUES_UPSTREAM=http://issues-service:8000 \
    BUSINESS_UPSTREAM=http://business-service:8000 \
    REWARDS_UPSTREAM=http://rewards-service:8000 \
    NOTIFICATION_UPSTREAM=http://notification-service:8000 \
    ANALYTICS_UPSTREAM=http://analytics-service:8000
