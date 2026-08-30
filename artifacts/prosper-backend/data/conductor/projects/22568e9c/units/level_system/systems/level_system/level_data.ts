interface LevelData {
    id: string;
    layout: number[][];
    coins: { x: number; y: number }[];
    obstacles: { x: number; y: number; w: number; h: number }[];
}

const sanitizeLevelData = (data: any): LevelData | null => {
    if (!data || !data.id || !data.layout || !data.coins || !data.obstacles) return null;
    // Basic validation, expand as necessary
    return {
        id: data.id,
        layout: data.layout,
        coins: data.coins.map(c => ({ x: c.x, y: c.y })),
        obstacles: data.obstacles.map(o => ({ x: o.x, y: o.y, w: o.w, h: o.h }))
    };
};

export { LevelData, sanitizeLevelData };