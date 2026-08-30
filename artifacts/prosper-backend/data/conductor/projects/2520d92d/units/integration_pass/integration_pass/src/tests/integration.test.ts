import { expect } from 'chai';
import { game } from './main';
import PlayerController from '../player_controller/src/main';

describe('Integration Pass Tests', () => {
  it('Should initialize game without errors', () => {
    expect(game).to.be.an('object');
  });

  it('Player Controller should be instanced correctly', () => {
    const player = new PlayerController(game.scene.get('main'));
    expect(player).to.be.an('object');
  });
});