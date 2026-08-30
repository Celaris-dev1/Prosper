package main
import (
	"context"
	"fmt"
	"time"
	"merge/internal/orchestrator"
)
func main() {
	r := orchestrator.NewMCPRegistry()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	err := r.Dial(ctx, "demo", "python3", []string{"/tmp/mcp-demo/server.py"}, nil)
	fmt.Println("dial err:", err)
	fmt.Println("tools:", r.ToolNames())
}
