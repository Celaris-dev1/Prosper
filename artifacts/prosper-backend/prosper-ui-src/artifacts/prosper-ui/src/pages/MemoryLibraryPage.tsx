/*
 * MemoryLibraryPage.tsx
 * ======================
 * H2 - Memory Library Tab for Prosper v5.51
 *
 * New tab in the UI called Memory Library.
 * - Lists all GDDs uploaded by the current user
 * - Shows: name, upload date, chunk count, size
 * - Delete button per GDD
 * - Uses GDDUploadDialog for uploading new GDDs
 */
import { useState, useEffect } from "react";
import { GDDUploadDialog, MemoryLibrary } from "@/components/GDDUpload";
import { Button } from "@/components/ui/button";
import { BookOpen, Upload } from "lucide-react";

export function MemoryLibraryPage() {
 return (
 <div className="flex flex-col h-full w-full p-4 gap-4">
 <div className="flex items-center justify-between">
 <div>
 <h2 className="font-semibold text-lg">Memory Library</h2>
 <p className="text-sm text-muted-foreground">
 Manage your uploaded Game Design Documents
 </p>
 </div>
 <GDDUploadDialog
 trigger={
 <Button className="gap-2">
 <Upload className="w-4 h-4" />
 Upload GDD
 </Button>
 }
 />
 </div>

 <div className="flex-1 min-h-0">
 <MemoryLibrary
 onDeleteGDD={(gdd_id) => {
 // Refresh the list after deletion
 window.location.reload();
 }}
 />
 </div>
 </div>
 );
}

export default MemoryLibraryPage;
