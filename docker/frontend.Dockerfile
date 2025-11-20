FROM node:20.17-slim

ADD frontend /app
WORKDIR /app

# Main dependencies
RUN npm install -d

EXPOSE 3000
