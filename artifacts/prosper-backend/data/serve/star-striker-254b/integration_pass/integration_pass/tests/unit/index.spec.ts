import { Game } from './game';
import { expect } from 'chai';

describe('Game Integration', () => {
  it('Should initialize all systems without errors', () => {
    const game = new Game();
    expect(game).to.be.an('object');
    // TODO: Deepen tests to cover system initializations
  });
});