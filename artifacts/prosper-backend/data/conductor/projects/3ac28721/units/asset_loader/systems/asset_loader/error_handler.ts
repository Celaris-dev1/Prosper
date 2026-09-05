export class AssetLoadError extends Error {
  constructor(
    message: string,
    public readonly assetKey: string,
    public readonly url: string
  ) {
    super(message);
    this.name = 'AssetLoadError';
  }
}

export function logAssetError(error: AssetLoadError): void {
  console.error(`[AssetLoader] Failed to load asset "${error.assetKey}" from ${error.url}: ${error.message}`);
}

export function handleAssetError(error: AssetLoadError, fallbackUrl?: string): string {
  logAssetError(error);
  if (fallbackUrl) {
    console.warn(`[AssetLoader] Using fallback for "${error.assetKey}"`);
    return fallbackUrl;
  }
  throw error;
}