FROM ubuntu:latest
LABEL authors="l1064003"

FROM node:18-alpine
WORKDIR /app

COPY package*.json ./
COPY . .

RUN npm install -g vite && npm install

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host"]

ENTRYPOINT ["top", "-b"]