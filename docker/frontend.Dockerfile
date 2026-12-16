# dev: Vite dev server, used by docker-compose (target: dev)
FROM node:24-alpine AS dev
# not /app: Vite skips the landing index.html when the root is /app and holds an app/ folder
WORKDIR /src
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host"]

# build: static bundle
FROM dev AS build
RUN npm run build

# prod: static files on nginx (default build target)
FROM nginx:1.29-alpine AS prod
COPY --from=build /src/dist /usr/share/nginx/html
EXPOSE 80
