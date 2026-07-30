import { useState } from "react";
import { useConnection } from "@/lib/useConnection";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";

export function ConnectionModal() {
  const { isConnected, setConnection } = useConnection();
  const [url, setUrl] = useState("/prosper-api");
  const [secret, setSecret] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (url && secret) {
      setConnection(url, secret);
    }
  };

  // Only show if not connected
  if (isConnected) return null;

  return (
    <Dialog open={true}>
      <DialogContent className="sm:max-w-[425px]">
        <DialogHeader>
          <DialogTitle>Connect to Prosper</DialogTitle>
          <DialogDescription>
            Enter your Prosper backend URL and secret key to connect.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 pt-4">
          <div className="space-y-2">
            <Label htmlFor="url">Backend URL</Label>
            <Input
              id="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="/prosper-api"
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="secret">Secret Key</Label>
            <Input
              id="secret"
              type="password"
              value={secret}
              onChange={(e) => setSecret(e.target.value)}
              placeholder="Enter your X-Prosper-Secret"
              required
            />
          </div>
          <Button type="submit" className="w-full">
            Connect
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
