FROM node:20-slim

WORKDIR /app

# Puppeteer + Chrome dependencies
RUN apt-get update && apt-get install -y \
    chromium \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libx11-xcb1 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libxss1 \
    libxtst6 \
    xdg-utils \
    wget \
    tini \
    && rm -rf /var/lib/apt/lists/*

# Tell Puppeteer to use installed Chromium
ENV PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium

COPY --chown=node:node package*.json ./
RUN npm install

COPY --chown=node:node . .

# Mountable runtime dirs owned by the unprivileged user
RUN mkdir -p /app/whatsapp-session /app/sessions /app/downloads \
    && chown -R node:node /app/whatsapp-session /app/sessions /app/downloads

USER node

EXPOSE 3001

# Tini reaps zombie Chromium processes on container exit
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["node", "index.js"]
