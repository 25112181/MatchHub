FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt "psycopg[binary]"
COPY matchhub_core/ matchhub_core/
COPY server/ server/
COPY run.py ./
COPY --from=web /web/dist web/dist
EXPOSE 8000
CMD ["python", "run.py", "--host", "0.0.0.0"]
