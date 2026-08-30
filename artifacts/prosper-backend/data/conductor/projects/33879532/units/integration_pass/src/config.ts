export const gameConfig = {
  width: 800,
  height: 600,
  debug: process.env.NODE_ENV === 'development' ? true : false
};

export const env = {
  apiEndpoint: process.env.API_ENDPOINT || '',
  // Add other environment variables as needed
};