type EventCallback = (...args: any[]) => void;
type Listener = { callback: EventCallback; context: any };

export class EventBus {
  private listeners: Map<string, Listener[]> = new Map();

  on(event: string, callback: EventCallback, context?: any): void {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event)!.push({ callback, context });
  }

  off(event: string, callback: EventCallback, context?: any): void {
    const listeners = this.listeners.get(event);
    if (listeners) {
      const index = listeners.findIndex(l => l.callback === callback && l.context === context);
      if (index !== -1) {
        listeners.splice(index, 1);
      }
    }
  }

  emit(event: string, ...args: any[]): void {
    const listeners = this.listeners.get(event);
    if (listeners) {
      // Copy to avoid mutation during emit
      [...listeners].forEach(({ callback, context }) => callback.apply(context, args));
    }
  }

  clear(): void {
    this.listeners.clear();
  }
}

export const uiEventBus = new EventBus();