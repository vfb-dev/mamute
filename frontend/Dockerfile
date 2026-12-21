FROM node:26-bookworm-slim

WORKDIR /app
COPY . .
RUN npm ci

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]