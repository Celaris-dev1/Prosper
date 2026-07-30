"use client";

import React, { useState, useRef, useEffect, KeyboardEvent, ChangeEvent } from 'react';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  tool_name?: string;
  tool_args?: Record<string, any>;
  response?: string;
  timestamp: string;
}

interface MCPTool {
  name: string;
  description: string;
  server: string;
  original_name: string;
}

interface ChatPanelProps {
  onClose?: () => void;
}

const ChatPanel: React.FC<ChatPanelProps> = ({ onClose }) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [tools, setTools] = useState<MCPTool[]>([]);
  const [showTools, setShowTools] = useState(false);
  const [filteredTools, setFilteredTools] = useState<MCPTool[]>([]);
  const [toolFilter, setToolFilter] = useState('');
  const [activeTool, setActiveTool] = useState<MCPTool | null>(null);
  const [toolArgs, setToolArgs] = useState<Record<string, string>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Fetch available tools on mount
  useEffect(() => {
    fetchTools();
    inputRef.current?.focus();
  }, []);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Filter tools based on input
  useEffect(() => {
    if (toolFilter) {
      setFilteredTools(tools.filter(t =>
        t.name.toLowerCase().includes(toolFilter.toLowerCase()) ||
        t.description.toLowerCase().includes(toolFilter.toLowerCase())
      ));
    } else {
      setFilteredTools(tools);
    }
  }, [toolFilter, tools]);

  const fetchTools = async () => {
    try {
      const response = await fetch('/chat/tools', {
        headers: {
          'X-Prosper-Secret': 'prospernwo'
        }
      });
      if (response.ok) {
        const data = await response.json();
        setTools(data.tools || []);
        setFilteredTools(data.tools || []);
      }
    } catch (error) {
      console.error('Failed to fetch tools:', error);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await fetch('/api/chat/history?limit=50', {
        headers: {
          'X-Prosper-Secret': 'prospernwo'
        }
      });
      if (response.ok) {
        const data = await response.json();
        setMessages(data.history || []);
      }
    } catch (error) {
      console.error('Failed to fetch history:', error);
    }
  };

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);

    // Auto-show tools if input starts with /
    if (e.target.value.startsWith('/')) {
      const cmd = e.target.value.slice(1).split(' ')[0];
      setToolFilter(cmd);
      setShowTools(true);
    } else {
      setShowTools(false);
    }
  };

  const handleToolSelect = (tool: MCPTool) => {
    const slashCommand = `/${tool.name} `;
    setInputValue(slashCommand);
    setShowTools(false);
    setToolFilter('');
    inputRef.current?.focus();
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (showTools) {
      // Handle arrow keys for tool navigation
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        // Navigate through filtered tools
      } else if (e.key === 'Tab') {
        e.preventDefault();
        if (filteredTools.length > 0) {
          handleToolSelect(filteredTools[0]);
        }
      } else if (e.key === 'Escape') {
        setShowTools(false);
        setToolFilter('');
      }
    }

    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSend = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: inputValue,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);
    setShowTools(false);

    try {
      const response = await fetch('/chat/send', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Prosper-Secret': 'prospernwo'
        },
        body: JSON.stringify({ message: inputValue, mode: 'auto', use_mcp: true }),
      });

      if (response.ok) {
        const data = await response.json();
        const assistantMessage: ChatMessage = {
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: data.response,
          tool_name: data.tool_name,
          tool_args: data.tool_args,
          response: data.tool_result,
          timestamp: new Date().toISOString(),
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        const error = await response.json();
        const errorMessage: ChatMessage = {
          id: (Date.now() + 1).toString(),
          role: 'assistant',
          content: `Error: ${error.detail || 'Failed to get response'}`,
          timestamp: new Date().toISOString(),
        };
        setMessages(prev => [...prev, errorMessage]);
      }
    } catch (error) {
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Error: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date().toISOString(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClear = () => {
    setMessages([]);
  };

  const parseCommand = (text: string) => {
    if (!text.startsWith('/')) return null;
    const parts = text.slice(1).split(' ');
    return parts[0];
  };

  const getCommandText = (text: string) => {
    if (!text.startsWith('/')) return text;
    const cmd = text.slice(1).split(' ')[0];
    return `/${cmd}`;
  };

  const getCommandArgs = (text: string) => {
    if (!text.startsWith('/')) return '';
    const parts = text.slice(1).split(' ');
    return parts.slice(1).join(' ');
  };

  const groupedTools = filteredTools.reduce((acc, tool) => {
    const prefix = tool.name.split('__')[0];
    if (!acc[prefix]) {
      acc[prefix] = [];
    }
    acc[prefix].push(tool);
    return acc;
  }, {} as Record<string, MCPTool[]>);

  return (
    <div className="fixed bottom-0 right-0 top-0 w-full max-w-md bg-white dark:bg-gray-900 border-l dark:border-gray-700 flex flex-col z-50">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b dark:border-gray-700">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-blue-600 rounded flex items-center justify-center">
            <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
          </div>
          <h2 className="text-lg font-semibold dark:text-white">Chat</h2>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={fetchHistory}
            className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            title="Load history"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </button>
          <button
            onClick={handleClear}
            className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            title="Clear chat"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
          {onClose && (
            <button
              onClick={onClose}
              className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          )}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50 dark:bg-gray-800">
        {messages.length === 0 ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <p>Start a conversation...</p>
            <p className="text-sm mt-2">Type / to see available tools</p>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-xs lg:max-w-md rounded-lg px-4 py-2 ${msg.role === 'user'
                  ? 'bg-blue-600 text-white dark:bg-blue-700'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-gray-100'}`}
              >
                {msg.tool_name && (
                  <div className="text-xs opacity-75 mb-1">
                    Tool: {msg.tool_name}
                  </div>
                )}
                <div className="whitespace-pre-wrap break-words">
                  {msg.content}
                </div>
                {msg.response && msg.response !== msg.content && (
                  <div className="mt-2 p-2 bg-gray-100 dark:bg-gray-800 rounded text-xs">
                    <pre className="whitespace-pre-wrap">{msg.response.slice(0, 500)}{msg.response.length > 500 ? '...' : ''}</pre>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-gray-200 dark:bg-gray-700 rounded-lg px-4 py-2">
              <div className="flex gap-1">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Tool suggestions (when typing /) */}
      {showTools && filteredTools.length > 0 && (
        <div className="border-t dark:border-gray-700 bg-white dark:bg-gray-900 p-2">
          <div className="space-y-1 max-h-48 overflow-y-auto">
            {Object.entries(groupedTools).map(([prefix, prefixTools]) => (
              <div key={prefix}>
                <div className="px-2 py-1 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase sticky top-0 bg-white dark:bg-gray-900">
                  {prefix}
                </div>
                {prefixTools.map((tool) => (
                  <button
                    key={tool.name}
                    onClick={() => handleToolSelect(tool)}
                    className="w-full text-left px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800 rounded flex items-center gap-2"
                  >
                    <span className="text-blue-600 dark:text-blue-400 font-mono text-xs">/{tool.name}</span>
                    <span className="text-gray-600 dark:text-gray-300 text-xs">{tool.description.slice(0, 60)}...</span>
                  </button>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="border-t dark:border-gray-700 p-4 bg-white dark:bg-gray-900">
        <div className="flex gap-2">
          <input
            ref={inputRef}
            type="text"
            value={inputValue}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder="Type a message or / for tools..."
            disabled={isLoading}
            className="flex-1 border dark:border-gray-600 rounded-lg px-4 py-2 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            onClick={handleSend}
            disabled={isLoading || !inputValue.trim()}
            className="p-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        </div>
        <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
          {tools.length} tools available | Type / to list
        </div>
      </div>
    </div>
  );
};

export default ChatPanel;
