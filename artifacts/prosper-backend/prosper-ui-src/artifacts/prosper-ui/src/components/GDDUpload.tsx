/*
 * GDDUpload.tsx
 * ==============
 * H1, H2, H3 - GDD Upload UI Components for Prosper v5.51
 *
 * H1: GDD Upload UI
 * - Add an Upload GDD button to the game creation screen
 * - File picker that accepts PDF, TXT, DOCX, MD
 * - Upload progress bar showing chunking status
 * - On complete: show success message with GDD name and chunk count
 *
 * H2: Memory Library Tab
 * - New tab in the UI called Memory Library
 * - Lists all GDDs uploaded by the current user
 * - Shows: name, upload date, chunk count, size
 * - Delete button per GDD
 *
 * H3: Build from Memory UI
 * - In the All Games tab, add a Build from Memory option
 * - Dropdown shows all GDDs in Memory Library
 * - Selecting a GDD sets it as context for the next build
 * - Label on the build card shows which GDD it was built from
 *
 * This file contains all React components for GDD upload and management.
 */
import { useState, useEffect, useRef, ChangeEvent } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { toast } from "sonner";
import { Upload, FileText, Trash2, CheckCircle, Clock, XCircle, BookOpen, RefreshCw } from "lucide-react";


// =============================================================================
// TYPES
// =============================================================================

interface GDDListItem {
  gdd_id: string;
  name: string;
  upload_date: string;
  chunk_count: number;
  file_size: number;
  status: string;
}

interface GDDListResponse {
  gdds: GDDListItem[];
  count: number;
}

interface GDDDetailResponse {
  gdd_id: string;
  name: string;
  upload_date: string;
  chunk_count: number;
  file_size: number;
  chunks: Array<{
    chunk_id: string;
    content: string;
    order: number;
    token_count: number;
    section: string;
  }>;
}

interface UploadResponse {
  gdd_id: string;
  name: string;
  chunk_count: number;
  status: string;
  file_size: number;
  upload_date: string;
  chunks: Array<{
    chunk_id: string;
    gdd_id: string;
    order: number;
    token_count: number;
    section: string;
    created_at: string;
  }>;
}


// =============================================================================
// HELPER FUNCTIONS
// =============================================================================

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(isoDate: string): string {
  const date = new Date(isoDate);
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}

const ALLOWED_EXTENSIONS = ['.pdf', '.txt', '.docx', '.md', '.markdown'];


// =============================================================================
// H1: GDD Upload Dialog Component
// =============================================================================

interface GDDUploadDialogProps {
  onUploadComplete?: (gdd: GDDListItem) => void;
  trigger?: React.ReactNode;
}

function GDDUploadDialog({ onUploadComplete, trigger }: GDDUploadDialogProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [currentChunk, setCurrentChunk] = useState(0);
  const [totalChunks, setTotalChunks] = useState(0);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (!selectedFile) return;

    // Validate file type
    const extension = '.' + selectedFile.name.split('.').pop()?.toLowerCase();
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      toast.error(`File type not allowed. Allowed: ${ALLOWED_EXTENSIONS.join(', ')}`);
      return;
    }

    // Validate file size (10 MB max)
    if (selectedFile.size > 10 * 1024 * 1024) {
      toast.error('File too large. Maximum size: 10 MB');
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) return;

    setIsUploading(true);
    setProgress(0);
    setCurrentChunk(0);

    try {
      const formData = new FormData();
      formData.append('file', file);

      // Upload the file
      const response = await prosperFetch('/upload-gdd', {
        method: 'POST',
        body: formData,
        // Don't set Content-Type header - let browser set it with boundary
        headers: {},
      }) as UploadResponse;

      setProgress(100);
      toast.success(`GDD uploaded successfully: ${response.name} (${response.chunk_count} chunks)`);

      // Notify parent
      if (onUploadComplete) {
        onUploadComplete({
          gdd_id: response.gdd_id,
          name: response.name,
          upload_date: response.upload_date,
          chunk_count: response.chunk_count,
          file_size: response.file_size,
          status: response.status,
        });
      }

      setIsOpen(false);
      setFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (error) {
      toast.error(`Upload failed: ${error}`);
    } finally {
      setIsUploading(false);
    }
  };

  const handleDialogClose = () => {
    setIsOpen(false);
    setFile(null);
    setProgress(0);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleDialogClose}>
      <DialogTrigger asChild>
        {trigger || (
          <Button variant="outline" className="gap-2">
            <Upload className="w-4 h-4" />
            Upload GDD
          </Button>
        )}
      </DialogTrigger>

      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            Upload Game Design Document
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="border-2 border-dashed border-muted rounded-lg p-6 text-center">
            <Input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              accept=".pdf,.txt,.docx,.md,.markdown"
              className="hidden"
              id="gdd-upload-input"
            />
            <Label htmlFor="gdd-upload-input" className="cursor-pointer">
              <Upload className="w-12 h-12 mx-auto text-muted-foreground mb-2" />
              <span className="text-sm font-medium">
                {file ? file.name : 'Click to browse or drag and drop'}
              </span>
              <p className="text-xs text-muted-foreground mt-1">
                Supports: PDF, TXT, DOCX, MD (Max 10 MB)
              </p>
            </Label>
          </div>

          {file && (
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">File:</span>
                <span className="font-mono truncate max-w-[300px]">{file.name}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Size:</span>
                <span>{formatFileSize(file.size)}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Type:</span>
                <span className="capitalize">{file.name.split('.').pop()?.toUpperCase()}</span>
              </div>
            </div>
          )}

          {isUploading && (
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Progress:</span>
                <span>{progress}%</span>
              </div>
              <Progress value={progress} />
              {totalChunks > 0 && (
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Chunking:</span>
                  <span>Chunk {currentChunk} of {totalChunks}</span>
                </div>
              )}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={handleDialogClose}
            disabled={isUploading}
          >
            Cancel
          </Button>
          <Button
            onClick={handleUpload}
            disabled={!file || isUploading}
            className="gap-2"
          >
            {isUploading ? (
              <>
                <Clock className="w-4 h-4 animate-spin" />
                Uploading...
              </>
            ) : (
              <>
                <Upload className="w-4 h-4" />
                Upload GDD
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}


// =============================================================================
// H2: Memory Library Component
// =============================================================================

interface MemoryLibraryProps {
  onSelectGDD?: (gdd: GDDListItem) => void;
  onDeleteGDD?: (gdd_id: string) => void;
}

function MemoryLibrary({ onSelectGDD, onDeleteGDD }: MemoryLibraryProps) {
  const [gdds, setGdds] = useState<GDDListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchGDDs = async () => {
    try {
      setLoading(true);
      const response = await prosperFetch('/memory/gdds') as GDDListResponse;
      // Filter out any GDDs with empty or invalid IDs
      const validGDDs = (response.gdds || []).filter(gdd =>
        gdd.gdd_id && gdd.gdd_id.trim() !== ''
      );
      setGdds(validGDDs);
      setError(null);
    } catch (err) {
      setError(`Failed to fetch GDDs: ${err}`);
      toast.error(`Failed to fetch GDDs: ${err}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGDDs();
  }, []);

  const handleDelete = async (gdd_id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!onDeleteGDD) return;

    try {
      await prosperFetch(`/memory/gdds/${gdd_id}`, {
        method: 'DELETE',
      });
      onDeleteGDD(gdd_id);
      toast.success(`GDD deleted successfully`);
    } catch (err) {
      toast.error(`Failed to delete GDD: ${err}`);
    }
  };

  const handleSelect = (gdd: GDDListItem) => {
    if (onSelectGDD) {
      onSelectGDD(gdd);
    }
  };

  const handleRefresh = () => {
    fetchGDDs();
  };

  return (
    <Card className="flex-1">
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle className="flex items-center gap-2">
            <BookOpen className="w-5 h-5" />
            Memory Library
          </CardTitle>
          <CardDescription>
            All uploaded Game Design Documents
          </CardDescription>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={handleRefresh}
          disabled={loading}
        >
          <RefreshCw className="w-4 h-4" />
        </Button>
      </CardHeader>

      <CardContent>
        {loading ? (
          <div className="flex items-center justify-center py-8">
            <Clock className="w-6 h-6 animate-spin" />
            <span className="ml-2 text-muted-foreground">Loading...</span>
          </div>
        ) : error ? (
          <div className="text-red-500 text-sm">{error}</div>
        ) : gdds.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <BookOpen className="w-12 h-12 mx-auto mb-2 opacity-50" />
            <p>No GDDs uploaded yet</p>
            <p className="text-xs mt-1">Upload a GDD to get started</p>
          </div>
        ) : (
          <ScrollArea className="h-[400px]">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Upload Date</TableHead>
                  <TableHead>Chunks</TableHead>
                  <TableHead>Size</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {gdds.map((gdd) => (
                  <TableRow
                    key={gdd.gdd_id}
                    onClick={() => handleSelect(gdd)}
                    className="cursor-pointer hover:bg-muted/50"
                  >
                    <TableCell className="font-medium">{gdd.name}</TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {formatDate(gdd.upload_date)}
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">{gdd.chunk_count}</Badge>
                    </TableCell>
                    <TableCell className="text-sm">
                      {formatFileSize(gdd.file_size)}
                    </TableCell>
                    <TableCell>
                      <Badge variant={gdd.status === 'complete' ? 'default' : 'secondary'}>
                        {gdd.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={(e) => handleDelete(gdd.gdd_id, e)}
                        className="h-8 w-8"
                      >
                        <Trash2 className="w-4 h-4 text-destructive" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}


// =============================================================================
// H3: Build from Memory Selector Component
// =============================================================================

interface BuildFromMemoryProps {
  onSelectGDD?: (gdd: GDDListItem) => void;
  selectedGDD?: GDDListItem | null;
}

function BuildFromMemorySelector({ onSelectGDD, selectedGDD }: BuildFromMemoryProps) {
  const [gdds, setGdds] = useState<GDDListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchGDDs = async () => {
    try {
      setLoading(true);
      const response = await prosperFetch('/memory/gdds') as GDDListResponse;
      // Filter out any GDDs with empty IDs to prevent SelectItem errors
      setGdds((response.gdds || []).filter(gdd => gdd.gdd_id && gdd.gdd_id.trim() !== ''));
      setError(null);
    } catch (err) {
      setError(`Failed to fetch GDDs: ${err}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGDDs();
  }, []);

  const handleSelect = (gdd_id: string) => {
    const selected = gdds.find(g => g.gdd_id === gdd_id);
    if (selected && onSelectGDD) {
      onSelectGDD(selected);
    }
  };

  const placeholderValue = "__placeholder__";

  return (
    <div className="space-y-2">
      <Label>Build from Memory (GDD)</Label>
      <Select
        value={selectedGDD?.gdd_id && selectedGDD.gdd_id.trim() !== '' ? selectedGDD.gdd_id : placeholderValue}
        onValueChange={handleSelect}
        disabled={loading || gdds.length === 0}
      >
        <SelectTrigger>
          <SelectValue placeholder="Select a GDD from memory" />
        </SelectTrigger>
        <SelectContent>
          {loading ? (
            <SelectItem value="__loading__" disabled>
              <Clock className="w-4 h-4 animate-spin mr-2" />
              Loading...
            </SelectItem>
          ) : gdds.length === 0 ? (
            <SelectItem value="__empty__" disabled>
              No GDDs available
            </SelectItem>
          ) : (
            [
              <SelectItem key="__placeholder__" value="__placeholder__" disabled>
                Select a GDD from memory
              </SelectItem>,
              ...gdds.map((gdd) => (
                <SelectItem key={gdd.gdd_id} value={gdd.gdd_id}>
                  <div className="flex flex-col">
                    <span>{gdd.name}</span>
                    <span className="text-xs text-muted-foreground">
                      {gdd.chunk_count} chunks · {formatFileSize(gdd.file_size)}
                    </span>
                  </div>
                </SelectItem>
              ))
            ]
          )}
        </SelectContent>
      </Select>
      {selectedGDD && selectedGDD.gdd_id && selectedGDD.gdd_id.trim() !== '' && (
        <div className="text-xs text-muted-foreground flex items-center gap-2">
          <CheckCircle className="w-3 h-3 text-green-500" />
          Selected: {selectedGDD.name} ({selectedGDD.chunk_count} chunks)
        </div>
      )}
    </div>
  );
}


// =============================================================================
// GDD Badge Component (for build cards)
// =============================================================================

interface GDDBadgeProps {
  gddName: string;
  gddId: string;
}

function GDDBadge({ gddName, gddId }: GDDBadgeProps) {
  return (
    <div className="flex items-center gap-1.5 text-xs bg-blue-500/10 text-blue-600 px-2 py-0.5 rounded-full">
      <BookOpen className="w-3 h-3" />
      <span className="truncate max-w-[120px]">
        {gddName}
      </span>
    </div>
  );
}


// =============================================================================
// EXPORTS
// =============================================================================

export {
  GDDUploadDialog as default,
GDDUploadDialog,
  MemoryLibrary,
  BuildFromMemorySelector,
  GDDBadge,
};

export type {
  GDDListItem,
  GDDListResponse,
  GDDDetailResponse,
  UploadResponse,
  GDDUploadDialogProps,
  MemoryLibraryProps,
  BuildFromMemoryProps,
};
