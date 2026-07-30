"use client";

import React, { useState, useEffect } from 'react';
import ChatPanel from '../components/ChatPanel';

interface MCPTool {
  name: string;
  description: string;
  server: string;
}

const ChatPage: React.FC = () => {
  const [tools, setTools] = useState<MCPTool[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Fetch tools on mount
  useEffect(() => {
    fetchTools();
  }, []);

  const fetchTools = async () => {
    try {
      setIsLoading(true);
      const response = await fetch('/api/chat/tools');
      if (response.ok) {
        const data = await response.json();
        setTools(data.tools || []);
      }
    } catch (error) {
      console.error('Failed to fetch tools:', error);
    } finally {
      setIsLoading(false);
    }
  };

  // Group tools by prefix
  const groupedTools = tools.reduce((acc, tool) => {
    const prefix = tool.name.split('__')[0];
    if (!acc[prefix]) {
      acc[prefix] = [];
    }
    acc[prefix].push(tool);
    return acc;
  }, {} as Record<string, MCPTool[]>);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-4">
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Chat with Prosper</h1>
            <p className="text-gray-600 dark:text-gray-400 mt-1">
              Use natural language or /commands to interact with all MCP tools
            </p>
          </div>
          <button
            onClick={fetchTools}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
          >
            Refresh Tools ({tools.length})
          </button>
        </div>

        {/* Tool Categories */}
        <div className="bg-gray-100 dark:bg-gray-800 rounded-lg p-4 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Available Tools</h2>

          {isLoading ? (
            <div className="text-center py-4">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto" />
              <p className="text-gray-600 dark:text-gray-400 mt-2">Loading tools...</p>
            </div>
          ) : Object.keys(groupedTools).length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400 text-center py-4">
              No MCP tools connected. Connect servers via MCP Settings.
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {Object.entries(groupedTools).map(([prefix, prefixTools]) => (
                <div key={prefix} className="bg-white dark:bg-gray-700 rounded-lg p-3">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-blue-600 dark:text-blue-400 font-mono font-semibold">{prefix}</span>
                    <span className="text-xs bg-gray-200 dark:bg-gray-600 px-2 py-1 rounded">{prefixTools.length} tools</span>
                  </div>
                  <div className="space-y-1">
                    {prefixTools.slice(0, 5).map((tool) => (
                      <div key={tool.name} className="text-sm">
                        <code className="text-blue-600 dark:text-blue-400 font-mono">{tool.name}</code>
                        <span className="text-gray-500 dark:text-gray-400"> - {tool.description.slice(0, 40)}...</span>
                      </div>
                    ))}
                    {prefixTools.length > 5 && (
                      <div className="text-xs text-gray-500 dark:text-gray-400">
                        +{prefixTools.length - 5} more
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Instructions */}
        <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4 mb-6">
          <h3 className="font-semibold text-blue-800 dark:text-blue-200 mb-2">How to use:</h3>
          <ul className="list-disc list-inside text-blue-700 dark:text-blue-300 space-y-1 text-sm">
            <li>Type normal messages for chat</li>
            <li>Type <code className="bg-blue-200 dark:bg-blue-800 px-1 rounded">/tool_name</code> to call a specific tool</li>
            <li>Type <code className="bg-blue-200 dark:bg-blue-800 px-1 rounded">/</code> to see tool suggestions</li>
            <li>Use JSON for complex arguments: <code className="bg-blue-200 dark:bg-blue-800 px-1 rounded">{'{{"key": "value"}}'}</code></li>
            <li>Or simple args: <code className="bg-blue-200 dark:bg-blue-800 px-1 rounded">/tool arg1=value arg2=value</code></li>
          </ul>
          <div className="mt-3 text-sm">
            <strong className="text-blue-800 dark:text-blue-200">Examples:</strong>
            <div className="mt-1 space-y-1">
              <code className="block bg-blue-200 dark:bg-blue-800 px-2 py-1 rounded text-xs">
                /design__generate_landing_page {'{{"title": "My Game", "theme": "dark"}}'}
              </code>
              <code className="block bg-blue-200 dark:bg-blue-800 px-2 py-1 rounded text-xs">
                /slides__generate_presentation {'{{"topic": "Game Design", "slides": 10}}'}
              </code>
              <code className="block bg-blue-200 dark:bg-blue-800 px-2 py-1 rounded text-xs">
                /docs__generate_readme {'{{"project": "My Game", "features": ["multiplayer"]}}'}
              </code>
            </div>
          </div>
        </div>

        {/* Chat Panel */}
        <div className="fixed bottom-0 right-0 w-full max-w-md">
          <ChatPanel />
        </div>

        {/* Spacer for fixed chat panel */}
        <div className="h-96" />
      </div>
    </div>
  );
};

export default ChatPage;
