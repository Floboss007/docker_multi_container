# syntax=docker/dockerfile:1
FROM nginx:1.27-alpine
RUN rm /etc/nginx/conf.d/default.conf
COPY conf.d/edge.conf /etc/nginx/conf.d/edge.conf
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
    CMD wget -qO- http://localhost/health/live >/dev/null 2>&1 || exit 1
CMD ["nginx", "-g", "daemon off;"]
