FROM node:24-bookworm-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci --ignore-scripts --omit=dev
COPY *.mjs *.html policies.json README.md ./
USER node
ENV BIND=0.0.0.0
EXPOSE 3030
CMD ["node","server.mjs"]
