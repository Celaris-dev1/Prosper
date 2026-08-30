import { PlayerController } from './controller';
import { Player } from '../models/player.model';
import { PhaserShim } from '../../phaser-shim';

jest.mock('../../phaser-shim');

describe('PlayerController', () => {
  let controller: PlayerController;
  let sceneMock: any;

  beforeEach(() => {
    sceneMock = {
      // Mock necessary scene methods here
      // Example:
      // add: jest.fn(),
    };
    controller = new PlayerController(sceneMock);
  });

  it('should create player instance', () => {
    expect(controller['player'] instanceof Player).toBeTruthy();
  });

  it('should update player on controller update', () => {
    const updateSpy = jest.spyOn(controller['player'], 'update');
    controller.update();
    expect(updateSpy).toHaveBeenCalledTimes(1);
  });
});