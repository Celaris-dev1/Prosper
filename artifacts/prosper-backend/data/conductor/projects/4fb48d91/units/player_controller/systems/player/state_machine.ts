import { Player } from './player';
import { InputHandler } from './input_handler';

export type PlayerState = 'idle' | 'run' | 'jump' | 'fall' | 'dead';

interface State {
  enter?: (player: Player, input: InputHandler) => void;
  update: (player: Player, input: InputHandler) => void;
  exit?: (player: Player, input: InputHandler) => void;
}

export class StateMachine {
  private states: Record<PlayerState, State>;
  private currentState: PlayerState = 'idle';

  constructor() {
    this.states = {
      idle: {
        enter: (player) => {
          player.setVelocityX(0);
          player.anims.play('idle', true);
        },
        update: (player, input) => {
          if (input.isLeft() || input.isRight()) {
            this.transition('run', player, input);
          }
          if (input.isJumpJustPressed() || input.consumeJumpBuffer()) {
            this.transition('jump', player, input);
          }
          if (player.body.velocity.y > 0) {
            this.transition('fall', player, input);
          }
        }
      },
      run: {
        enter: (player) => {
          player.anims.play('run', true);
        },
        update: (player, input) => {
          if (input.isLeft()) {
            player.setVelocityX(-player.speed);
            player.setFlipX(true);
          } else if (input.isRight()) {
            player.setVelocityX(player.speed);
            player.setFlipX(false);
          } else {
            this.transition('idle', player, input);
          }
          if (input.isJumpJustPressed() || input.consumeJumpBuffer()) {
            this.transition('jump', player, input);
          }
          if (player.body.velocity.y > 0) {
            this.transition('fall', player, input);
          }
        }
      },
      jump: {
        enter: (player) => {
          player.setVelocityY(-player.jumpVelocity);
          player.anims.play('jump', true);
        },
        update: (player, input) => {
          // Allow horizontal movement in air
          if (input.isLeft()) {
            player.setVelocityX(-player.speed);
            player.setFlipX(true);
          } else if (input.isRight()) {
            player.setVelocityX(player.speed);
            player.setFlipX(false);
          }
          if (player.body.velocity.y > 0) {
            this.transition('fall', player, input);
          }
        }
      },
      fall: {
        enter: (player) => {
          player.anims.play('fall', true);
        },
        update: (player, input) => {
          if (input.isLeft()) {
            player.setVelocityX(-player.speed);
            player.setFlipX(true);
          } else if (input.isRight()) {
            player.setVelocityX(player.speed);
            player.setFlipX(false);
          }
          // Coyote jump: allow jump shortly after leaving ground
          if (player.canCoyoteJump() && (input.isJumpJustPressed() || input.consumeJumpBuffer())) {
            this.transition('jump', player, input);
            return;
          }
          if (player.body.blocked.down) {
            if (input.isLeft() || input.isRight()) {
              this.transition('run', player, input);
            } else {
              this.transition('idle', player, input);
            }
          }
        }
      },
      dead: {
        enter: (player) => {
          player.setVelocity(0, 0);
          player.anims.play('dead', true);
        },
        update: () => {}
      }
    };
  }

  transition(newState: PlayerState, player: Player, input: InputHandler) {
    if (this.currentState === newState) return;
    const oldState = this.states[this.currentState];
    if (oldState.exit) oldState.exit(player, input);
    this.currentState = newState;
    const newStateObj = this.states[newState];
    if (newStateObj.enter) newStateObj.enter(player, input);
  }

  update(player: Player, input: InputHandler) {
    this.states[this.currentState].update(player, input);
  }

  getCurrentState(): PlayerState {
    return this.currentState;
  }

  setState(state: PlayerState, player: Player, input: InputHandler) {
    this.transition(state, player, input);
  }
}