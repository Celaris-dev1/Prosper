export const api = {
  fetchShipData: async () => {
    const response = await fetch(`${window.API_BASE_URL}/ships`);
    return await response.json();
  }
};