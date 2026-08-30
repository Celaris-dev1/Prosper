let API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';

export const api = {
    fetchEnemies: async () => {
        const response = await fetch(`${API_BASE_URL}/enemies`);
        return await response.json();
    },
    // TO DO: Add more API endpoints as needed
};