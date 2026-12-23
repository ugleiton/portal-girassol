FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
# A imagem do nginx troca ${PROXY_CONFIAVEL} pelo valor da variável ao iniciar.
ENV PROXY_CONFIAVEL=127.0.0.1
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
