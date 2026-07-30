export const Constants = {
    // Game dimensions
    GAME_WIDTH: 480,
    GAME_HEIGHT: 800,
    
    // Palette (Design Spec)
    PALETTE: {
        primary: '#FBBF24',
        secondary: '#34D399',
        background: '#87CEEB',
        surface: '#FFFFFF',
        text: '#1F2937',
        text_muted: '#6B7280',
        danger: '#EF4444',
        success: '#10B981',
        hud_bg: '#FFFFFFCC',
        hud_text: '#1F2937'
    },
    
    // Physics constants
    GRAVITY: 1500,
    FLAP_STRENGTH: -450,
    BIRD_SIZE: 40,
    GROUND_HEIGHT: 100,
    
    // Pipe configuration
    PIPE_WIDTH: 70,
    PIPE_GAP: 180,
    PIPE_SPEED: 200,
    PIPE_SPAWN_RATE: 1500,
    PIPE_MIN_HEIGHT: 100,
    PIPE_MAX_HEIGHT: 500,
    
    // Font sizes (Design Spec)
    FONT_HUD: 18,
    FONT_TITLE: 40,
    FONT_SCORE: 24,
    
    // Storage key
    HIGH_SCORE_KEY: 'flappy_bird_high_score'
};