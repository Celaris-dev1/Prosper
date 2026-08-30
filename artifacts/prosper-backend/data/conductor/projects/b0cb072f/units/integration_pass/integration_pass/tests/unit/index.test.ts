import { Game } from './game';
import { expect } from 'chai';

describe('Game Initialization', () => {
  it('Should create a new Game instance without errors', () => {
    const game = new Game();
    expect(game).to.be.an.instanceof(Game);
  });

  // TO DO: Add more tests for scene transitions, physics, and integrations
});