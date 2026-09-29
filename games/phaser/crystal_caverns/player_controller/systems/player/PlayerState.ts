export interface PlayerInputFrame {
  left: boolean;
  right: boolean;
  jumpDown: boolean;
  jumpPressed: boolean;
}

export class PlayerState {
  grounded = false;
  jumpsUsed = 0;
  lastGroundedAt = Number.NEGATIVE_INFINITY;
  private jumpQueuedAt = Number.NEGATIVE_INFINITY;
  private previousJumpDown = false;

  updateGrounded(isGrounded: boolean, timeMs: number): void {
    if (!Number.isFinite(timeMs)) return;

    if (isGrounded) {
      this.grounded = true;
      this.lastGroundedAt = timeMs;
      this.jumpsUsed = 0;
      return;
    }

    this.grounded = false;
  }

  queueJump(timeMs: number): void {
    if (Number.isFinite(timeMs)) this.jumpQueuedAt = timeMs;
  }

  hasBufferedJump(timeMs: number, bufferMs: number): boolean {
    if (!Number.isFinite(timeMs) || !Number.isFinite(bufferMs) || bufferMs < 0) {
      return false;
    }
    return timeMs >= this.jumpQueuedAt && timeMs - this.jumpQueuedAt <= bufferMs;
  }

  canJump(timeMs: number, coyoteTimeMs: number): boolean {
    if (!Number.isFinite(timeMs) || !Number.isFinite(coyoteTimeMs)) return false;
    if (this.grounded && this.jumpsUsed === 0) return true;

    const withinCoyote =
      this.jumpsUsed === 0 &&
      timeMs >= this.lastGroundedAt &&
      timeMs - this.lastGroundedAt <= Math.max(0, coyoteTimeMs);

    return withinCoyote || (!this.grounded && this.jumpsUsed === 1);
  }

  consumeJump(): number {
    if (this.jumpsUsed >= 2) return 0;
    this.jumpsUsed += 1;
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
    return this.jumpsUsed;
  }

  consumeJumpEdge(jumpDown: boolean, explicitPressed: boolean): boolean {
    const pressed = explicitPressed || (jumpDown && !this.previousJumpDown);
    this.previousJumpDown = jumpDown;
    return pressed;
  }

  clearJumpBuffer(): void {
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
  }

  reset(): void {
    this.grounded = false;
    this.jumpsUsed = 0;
    this.lastGroundedAt = Number.NEGATIVE_INFINITY;
    this.jumpQueuedAt = Number.NEGATIVE_INFINITY;
    this.previousJumpDown = false;
  }
}