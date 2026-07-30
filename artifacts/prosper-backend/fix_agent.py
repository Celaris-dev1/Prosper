#!/usr/bin/env python3
import sys

def fix_js(content):
    lines = content.split('\n')
    i = 0
    out = []
    n = len(lines)
    while i < n:
        line = lines[i]
        # 1. Fix the first fetch call in generateLuma3D
        if line.strip() == "const startResp = await fetch('https://api.lumalabs.ai/dream-machine/v1/generations/3d', {});":
            # Replace this line
            new_line = line.replace('{});', '{')
            out.append(new_line)
            i += 1
            # Process until we find the line that is exactly '      };' (with 6 spaces) and then change it to '      });'
            while i < n:
                l = lines[i]
                if l.rstrip() == '      };':
                    out.append('      });')
                    i += 1
                    break
                else:
                    out.append(l)
                    i += 1
            continue

        # 2. Fix the poll fetch call
        if line.strip() == "const pollResp = await fetch();":
            # We'll replace this line and the next three lines.
            # We'll keep the same indentation.
            indent = len(line) - len(line.lstrip())
            spaces = ' ' * indent
            out.append(spaces + "const pollResp = await fetch(`https://api.lumalabs.ai/dream-machine/v1/generations/${genId}`, {")
            # Skip the URL line (line i+1)
            i += 1
            # Skip the options line (line i+2)
            i += 1
            # Now we write the options line with an extra two spaces (so total indent+2)
            out.append(spaces + "  headers: { 'Authorization': `Bearer ${LUMA_API_KEY}` }")
            # And the closing line with the same indent as the fetch call line
            out.append(spaces + "});")
            # Skip the original closing line (which is now at i+1? Actually we have already skipped two lines, so the next line is the original closing line)
            i += 1
            continue

        # 3. Fix onProgress calls: change '};' to '});'
        if "if (onProgress) onProgress(" in line and line.strip().endswith('};'):
            line = line.replace('};', '});')
            out.append(line)
            i += 1
            continue

        # 4. Fix the console.warn in the catch block
        if line.strip().startswith("console.warn(`[Luma3D-API] Failed (${apiErr.message};") and 'falling back to Puppeteer.' in line:
            # We'll replace this line and possibly the next line.
            # We'll output a single line: console.warn(`[Luma3D-API] Failed (${apiErr.message}); falling back to Puppeteer.`);
            indent = len(line) - len(line.lstrip())
            line = ' ' * indent + "console.warn(`[Luma3D-API] Failed (${apiErr.message}); falling back to Puppeteer.`);"
            # We'll skip the next line if it looks like a continuation.
            if i+1 < n and ('app.use(requireSecret)' in lines[i+1] or 'falling back to Puppeteer' in lines[i+1]):
                i += 1  # skip the next line
            out.append(line)
            i += 1
            continue

        # 5. Fix puppeteer calls: page.goto, page.waitForSelector, page.type, waitForDownload
        # Change: await page.goto('url', { waitUntil: 'networkidle2' };
        # To:     await page.goto('url', { waitUntil: 'networkidle2' });
        if "await page.goto(" in line and line.strip().endswith('{ waitUntil: \\'networkidle2\\' };"):
            line = line.replace('{ waitUntil: \\'networkidle2\\' };"', '{ waitUntil: \\'networkidle2\\' }");')
            out.append(line)
            i += 1
            continue
        if "await page.waitForSelector(" in line and line.strip().endswith('{ timeout: 120000 };"):
            line = line.replace('{ timeout: 120000 };"', '{ timeout: 120000 }");')
            out.append(line)
            i += 1
            continue
        if 'await page.type(' in line and line.strip().endswith('{ delay: 50 };"):
            line = line.replace('{ delay: 50 };"', '{ delay: 50 }");')
            out.append(line)
            i += 1
            continue
        if 'const file = await waitForDownload(' in line and line.strip().endswith('{ timeoutMs: 60000 };"):
            line = line.replace('{ timeoutMs: 60000 };"', '{ timeoutMs: 60000 }");')
            out.append(line)
            i += 1
            continue

        # 6. Fix requireSecret line in auth middleware
        if "return res.status(401).json({ error: 'Unauthorized. Invalid X-Prosper-Secret.' };" in line:
            line = line.replace('};', '});')
            out.append(line)
            i += 1
            continue

        # 7. Fix puppeteer.launch closing brace
        if 'puppeteer.launch' in line and line.strip().endswith('};'):
            line = line.replace('};', '});')
            out.append(line)
            i += 1
            continue

        # 8. Fix setViewport line
        if "await page.setViewport(" in line and "{ width: 1280, height: 900 }" in line and not '});' in line:
            # We need to add a ) before the ;
            line = line.replace('{ width: 1280, height: 900 };"', '{ width: 1280, height: 900 }");')
            out.append(line)
            i += 1
            continue

        # 9. Fix ProsperScraper constructor calls
        if 'new ProsperScraper(b, {' in line and '});' not in line and '};' in line:
            line = line.replace('};', '});')
            out.append(line)
            i += 1
            continue

        # 10. Fix extra closing braces in try/catch/finally blocks
        # We'll look for a line that is exactly '};' (with possible whitespace) and if the previous line is also exactly '};' (with possible whitespace)
        # and the line before that ends with 'res.end();', then we skip this line (i.e., we do not add it to output).
        if line.strip() == '}':
            # Check if the last line in out is also '};' and the one before that ends with 'res.end();'
            if len(out) >= 2:
                last = out[-1]
                second_last = out[-2] if len(out) >= 2 else ''
                if last.strip() == '};' and second_last.strip().endswith('res.end();'):
                    # Skip adding this line (it's the extra closing brace)
                    i += 1
                    continue

        out.append(line)
        i += 1

    return '\n'.join(out)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python fix_agent.py <input_file>")
        sys.exit(1)
    input_file = sys.argv[1]
    with open(input_file, 'r') as f:
        content = f.read()
    fixed = fix_js(content)
    with open(input_file, 'w') as f:
        f.write(fixed)
    print(f"Fixed {input_file}")