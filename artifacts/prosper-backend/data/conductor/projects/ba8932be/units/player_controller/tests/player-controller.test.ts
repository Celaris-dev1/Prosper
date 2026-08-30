import { PlayerController } from './player-controller';
import { Phaser } from 'phaser';
import { api } from '../api';

jest.mock('../api');

describe('PlayerController', () => {
  let controller: PlayerController;
  let scene: jasmine.SpyObj<Phaser.Scene>;

  beforeEach(() => {
    scene = jasmine.createSpyObj('Scene', ['input', 'add']);
    controller = new PlayerController(scene, 10, 20);
    scene.add.calls.reset();
  });

  it('should create an instance', () => {
    expect(controller).toBeTruthy();
    expect(scene.add).toHaveBeenCalledWith(controller);
  });

  it('should move left', () => {
    const cursors = controller as any;
    cursors.cursors.left.isDown = true;
    controller.preUpdate(0, 0);
    expect(controller.x).toBeLessThan(10);
    expect(api.updatePlayerPosition).toHaveBeenCalledWith(controller.x, controller.y);
  });

  it('should move right', () => {
    const cursors = controller as any;
    cursors.cursors.right.isDown = true;
    controller.preUpdate(0, 0);
    expect(controller.x).toBeGreaterThan(10);
    expect(api.updatePlayerPosition).toHaveBeenCalledWith(controller.x, controller.y);
  });

  it('should move up', () => {
    const cursors = controller as any;
    cursors.cursors.up.isDown = true;
    controller.preUpdate(0, 0);
    expect(controller.y).toBeLessThan(20);
    expect(api.updatePlayerPosition).toHaveBeenCalledWith(controller.x, controller.y);
  });

  it('should move down', () => {
    const cursors = controller as any;
    cursors.cursors.down.isDown = true;
    controller.preUpdate(0, 0);
    expect(controller.y).toBeGreaterThan(20);
    expect(api.updatePlayerPosition).toHaveBeenCalledWith(controller.x, controller.y);
  });
});