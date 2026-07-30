import { cn } from "@/lib/utils";

interface StatusDotProps {
  status: "online" | "offline" | "degraded" | "active";
  className?: string;
}

export function StatusDot({ status, className }: StatusDotProps) {
  const getStatusColor = () => {
    switch (status) {
      case "online":
        return "bg-green-500";
      case "offline":
        return "bg-red-500";
      case "degraded":
        return "bg-yellow-500";
      case "active":
        return "bg-primary";
      default:
        return "bg-muted";
    }
  };

  return (
    <div className={cn("relative flex h-3 w-3", className)}>
      {status === "active" && (
        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
      )}
      <span
        className={cn(
          "relative inline-flex rounded-full h-3 w-3",
          getStatusColor()
        )}
      ></span>
    </div>
  );
}
