FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5173
# Vite dev server with HMR; proxies /api and /ws to VITE_DEV_BACKEND (set in compose).
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
