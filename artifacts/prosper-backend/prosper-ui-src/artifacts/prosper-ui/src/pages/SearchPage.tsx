import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Search, Plus } from "lucide-react";
import { toast } from "sonner";
import { motion } from "framer-motion";

interface SearchResult {
  id: string;
  title: string;
  content: string;
  url?: string;
  score?: number;
}

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Check for initial query from window (set by command)
  useEffect(() => {
    const initialQuery = (window as any).initialSearchQuery;
    if (initialQuery) {
      setQuery(initialQuery);
      // Clear it so it doesn't persist
      delete (window as any).initialSearchQuery;
      performSearch();
    }
  }, []);

  const performSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await prosperFetch("/search", {
        method: "POST",
        body: JSON.stringify({ query }),
      });
      // Assuming the API returns { results: [...] }
      const resData = data as { results: SearchResult[] };
      setResults(resData.results ?? []);
    } catch (err: any) {
      setError(err?.message || "Search failed");
      toast.error("Search failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    performSearch();
  };

  return (
    <div className="flex h-full w-full gap-4">
      {/* Sidebar - could be used for filters, history, etc. */}
      <div className="w-64 flex-shrink-0 flex flex-col gap-2 border-r pr-4">
        <div className="flex items-center gap-2 p-4 bg-muted rounded-lg">
          <Search className="h-4 w-4" />
          <h2 className="text-lg font-medium">Search</h2>
        </div>
        {/* Recent searches or filters could go here */}
        <div className="flex-1 flex-col">
          <Button
            onClick={() => {
              setQuery("");
              setResults([]);
            }}
            variant="outline"
            className="w-full"
          >
            Clear
          </Button>
        </div>
      </div>

      {/* Main Results Area */}
      <div className="flex-1 flex flex-col">
        <div className="flex items-end gap-2 bg-card border rounded-xl p-2 shadow-sm focus-within:ring-1 focus-within:ring-ring mb-4">
          <div className="flex-1 min-w-0">
            <input
              type="text"
              placeholder="Search Prosper..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  performSearch();
                }
              }}
              className="flex-1 bg-transparent px-3 py-2 text-sm outline-none"
            />
          </div>
          <Button onClick={handleSubmit} disabled={loading || !query.trim()} className="shrink-0">
            {loading ? (
              <Search className="h-4 w-4 animate-spin" />
            ) : (
              <Search className="h-4 w-4" />
            )}
          </Button>
        </div>

        {error && (
          <div className="p-4 bg-destructive/10 text-destructive border-b border-destructive/20">
            {error}
          </div>
        )}

        <ScrollArea className="flex-1 p-4">
          {results.length > 0 ? (
            <div className="space-y-4">
              {results.map((result, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="border rounded-lg p-4 bg-muted hover:bg-muted/80 transition-colors"
                >
                  <div className="flex-1">
                    {result.url ? (
                      <a
                        href={result.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-primary hover:underline"
                      >
                        {result.title}
                      </a>
                    ) : (
                      <h3 className="font-semibold text-lg">{result.title}</h3>
                    )}
                    <p className="mt-2 line-clamp-2 text-muted-foreground">
                      {result.content}
                    </p>
                    {result.score !== undefined && (
                      <p className="mt-2 text-xs text-muted-foreground">
                        Relevance: {Math.round(result.score * 100)}%
                      </p>
                    )}
                  </div>
                </motion.div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              {!loading && query ? (
                <>
                  <p className="text-muted-foreground">No results found for "{query}"</p>
                  <Button onClick={performSearch} variant="outline">
                    Search Again
                  </Button>
                </>
              ) : (
                <p className="text-muted-foreground">Enter a search query above</p>
              )}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}