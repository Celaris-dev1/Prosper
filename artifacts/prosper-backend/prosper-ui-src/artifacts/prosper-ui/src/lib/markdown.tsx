import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import "highlight.js/styles/github-dark.css";
import { CopyButton } from "@/components/CopyButton";

interface MarkdownRendererProps {
  content: string;
  className?: string;
}

function extractCodeString(children: React.ReactNode): string {
  let text = "";
  React.Children.forEach(children, (child) => {
    if (typeof child === "string") {
      text += child;
    } else if (React.isValidElement(child)) {
      const props = child.props as { children?: React.ReactNode };
      if (typeof props.children === "string") {
        text += props.children;
      } else if (props.children) {
        text += extractCodeString(props.children);
      }
    }
  });
  return text;
}

export function MarkdownRenderer({ content, className = "" }: MarkdownRendererProps) {
  return (
    <div className={`prose prose-invert max-w-none ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={{
          // ── Code blocks — scrollable + always-visible copy button ──
          pre({ node, className: preClassName, children, ...props }) {
            const codeString = extractCodeString(children);
            return (
              <div className="relative not-prose my-4 rounded-md overflow-hidden bg-[#0d1117]">
                {codeString && (
                  <div className="absolute top-2 right-2 z-10">
                    <CopyButton text={codeString} />
                  </div>
                )}
                <pre
                  className={`${preClassName ?? ""} overflow-x-auto max-w-full !my-0 !rounded-none`}
                  {...props}
                >
                  {children}
                </pre>
              </div>
            );
          },
          // ── Inline code ───────────────────────────────────────────
          code({ node, className: codeClassName, children, ...props }) {
            const isInline = !codeClassName;
            if (isInline) {
              return (
                <code className={`${codeClassName ?? ""} break-all`} {...props}>
                  {children}
                </code>
              );
            }
            return (
              <code className={codeClassName} {...props}>
                {children}
              </code>
            );
          },
          // ── Tables — wrap in overflow-x:auto so wide tables scroll
          // instead of pushing layout and visually clipping left-side text
          table({ children, ...props }) {
            return (
              <div className="overflow-x-auto w-full">
                <table {...props}>{children}</table>
              </div>
            );
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
