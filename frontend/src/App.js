import React, { useState, useCallback, useEffect, useRef } from 'react';
import '@/App.css';
import Editor from '@monaco-editor/react';
import { useHotkeys } from 'react-hotkeys-hook';
import jsYaml from 'js-yaml';
import axios from 'axios';

import { ResizablePanelGroup, ResizablePanel, ResizableHandle } from '@/components/ui/resizable';
import { Card, CardHeader, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Menubar,
  MenubarMenu,
  MenubarTrigger,
  MenubarContent,
  MenubarItem,
} from '@/components/ui/menubar';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Download, Upload, Copy, Code2, ArrowLeftRight, FileText } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const SAMPLE_DATA = {
  simple: {
    name: 'Simple Object',
    json: JSON.stringify({
      name: 'John Doe',
      age: 30,
      active: true,
      role: 'developer'
    }, null, 2)
  },
  array: {
    name: 'Uniform Array',
    json: JSON.stringify({
      users: [
        { id: 1, name: 'Alice', role: 'admin', active: true },
        { id: 2, name: 'Bob', role: 'user', active: true },
        { id: 3, name: 'Charlie', role: 'moderator', active: false }
      ]
    }, null, 2)
  },
  nested: {
    name: 'Nested Structure',
    json: JSON.stringify({
      company: {
        name: 'TechCorp',
        founded: 2020,
        departments: [
          { id: 1, name: 'Engineering', headcount: 50 },
          { id: 2, name: 'Sales', headcount: 30 }
        ],
        address: {
          street: '123 Main St',
          city: 'San Francisco',
          country: 'USA'
        }
      }
    }, null, 2)
  }
};

function App() {
  const [input, setInput] = useState('');
  const [output, setOutput] = useState('');
  const [inputFormat, setInputFormat] = useState('JSON');
  const [outputFormat, setOutputFormat] = useState('TOON');
  const [isConverting, setIsConverting] = useState(false);
  const [conversionStatus, setConversionStatus] = useState({ type: '', message: '' });
  const [validationStatus, setValidationStatus] = useState('Ready');
  const fileInputRef = useRef(null);
  const conversionTimerRef = useRef(null);

  // Force dark mode
  useEffect(() => {
    document.documentElement.classList.add('dark');
  }, []);

  const handleConvert = useCallback(async () => {
    if (!input.trim()) {
      setOutput('');
      setConversionStatus({ type: '', message: '' });
      setValidationStatus('Ready');
      return;
    }

    setIsConverting(true);
    setValidationStatus('Converting...');

    try {
      const response = await axios.post(`${API}/convert`, {
        input_text: input,
        input_format: inputFormat,
        output_format: outputFormat
      });

      setOutput(response.data.output_text);
      const duration = response.data.meta.duration_ms;
      const sizeReduction = ((1 - response.data.meta.size_out / response.data.meta.size_in) * 100).toFixed(1);
      
      setConversionStatus({ 
        type: 'success', 
        message: sizeReduction > 0 ? `${sizeReduction}% smaller` : 'Converted' 
      });
      setValidationStatus(`✓ Converted in ${duration}ms`);
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || 'Conversion failed';
      setConversionStatus({ type: 'error', message: errorMsg });
      setValidationStatus(`✗ Error: ${errorMsg}`);
      setOutput('');
    } finally {
      setIsConverting(false);
    }
  }, [input, inputFormat, outputFormat]);

  // Auto-convert with debounce
  useEffect(() => {
    if (conversionTimerRef.current) {
      clearTimeout(conversionTimerRef.current);
    }

    conversionTimerRef.current = setTimeout(() => {
      handleConvert();
    }, 500);

    return () => {
      if (conversionTimerRef.current) {
        clearTimeout(conversionTimerRef.current);
      }
    };
  }, [input, inputFormat, outputFormat, handleConvert]);

  const handleCopy = useCallback(() => {
    if (!output) {
      setConversionStatus({ type: 'error', message: 'Nothing to copy' });
      return;
    }
    navigator.clipboard.writeText(output);
    setConversionStatus({ type: 'success', message: 'Copied!' });
  }, [output]);

  const handleDownload = useCallback(() => {
    if (!output) {
      setConversionStatus({ type: 'error', message: 'Nothing to download' });
      return;
    }
    
    const extension = outputFormat === 'JSON' ? 'json' : outputFormat === 'YAML' ? 'yaml' : 'toon';
    const blob = new Blob([output], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `converted.${extension}`;
    a.click();
    URL.revokeObjectURL(url);
    setConversionStatus({ type: 'success', message: `Downloaded as ${extension}` });
  }, [output, outputFormat]);

  const handleFileUpload = useCallback((event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
      const content = e.target?.result;
      if (typeof content === 'string') {
        setInput(content);
        
        // Try to infer format from file extension
        const ext = file.name.split('.').pop()?.toLowerCase();
        if (ext === 'json') {
          setInputFormat('JSON');
        } else if (ext === 'yaml' || ext === 'yml') {
          setInputFormat('YAML');
        } else if (ext === 'toon') {
          setInputFormat('TOON');
        }
        
        setConversionStatus({ type: 'success', message: 'File loaded' });
      }
    };
    reader.readAsText(file);
  }, []);

  const loadSample = useCallback((sampleKey) => {
    const sample = SAMPLE_DATA[sampleKey];
    if (sample) {
      setInput(sample.json);
      setInputFormat('JSON');
      setConversionStatus({ type: 'success', message: `${sample.name} loaded` });
    }
  }, []);

  const swapFormats = useCallback(() => {
    if (!output) {
      setConversionStatus({ type: 'error', message: 'Nothing to swap' });
      return;
    }
    setInput(output);
    setOutput('');
    const temp = inputFormat;
    setInputFormat(outputFormat);
    setOutputFormat(temp);
    setConversionStatus({ type: 'success', message: 'Formats swapped' });
  }, [output, inputFormat, outputFormat]);

  // Keyboard shortcuts
  useHotkeys('mod+shift+c', (e) => {
    e.preventDefault();
    handleCopy();
  }, { enableOnFormTags: true });

  useHotkeys('mod+shift+s', (e) => {
    e.preventDefault();
    swapFormats();
  }, { enableOnFormTags: true });

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* SEO Content - Hidden but indexable */}
      <div className="sr-only" aria-hidden="true">
        <h1>TOON Converter - Free Online JSON to TOON Parser and Format Converter</h1>
        <p>
          Convert JSON to TOON, YAML to TOON, and TOON to JSON/YAML with our free online converter. 
          TOON (Token Oriented Object Notation) is a compact, human-readable data format designed for 
          LLM prompts with 50-70% token reduction compared to JSON.
        </p>
        <h2>Features</h2>
        <ul>
          <li>JSON to TOON converter with real-time conversion</li>
          <li>YAML to TOON parser and converter</li>
          <li>TOON to JSON bidirectional conversion</li>
          <li>TOON to YAML format conversion</li>
          <li>Automatic token efficiency calculation</li>
          <li>File upload and download support (.json, .yaml, .toon)</li>
          <li>Copy to clipboard functionality</li>
          <li>Sample templates for quick testing</li>
          <li>Monaco editor with syntax highlighting</li>
          <li>Character count for input and output</li>
        </ul>
        <h2>What is TOON Format?</h2>
        <p>
          TOON (Token Oriented Object Notation) is a token-efficient data serialization format 
          optimized for Large Language Models (LLMs). It uses tabular arrays and indentation-based 
          hierarchy to reduce token count by 50-70% compared to traditional JSON, making it ideal 
          for AI prompts, API calls, and data exchange with LLMs.
        </p>
        <h2>How to Use TOON Converter</h2>
        <ol>
          <li>Paste your JSON or YAML data in the input panel</li>
          <li>Select your input format (JSON, YAML, or TOON)</li>
          <li>Choose your desired output format (JSON, YAML, or TOON)</li>
          <li>Conversion happens automatically in real-time</li>
          <li>View token reduction percentage in the output header</li>
          <li>Copy or download the converted result</li>
        </ol>
      </div>

      {/* Header */}
      <header className="sticky top-0 z-20 border-b bg-card/80 backdrop-blur supports-[backdrop-filter]:bg-card/60">
        <div className="max-w-[1400px] mx-auto px-4 md:px-6 h-14 flex items-center gap-4">
          <div className="flex items-center gap-2">
            <Code2 className="w-6 h-6 text-primary" aria-hidden="true" />
            <h1 className="text-xl font-semibold tracking-tight">TOON Converter</h1>
          </div>
          
          <div className="flex-1 flex justify-center">
            <Button
              onClick={swapFormats}
              variant="outline"
              size="sm"
              data-testid="swap-formats-button"
              className="gap-2"
              aria-label="Swap input and output formats"
            >
              <ArrowLeftRight className="w-4 h-4" aria-hidden="true" />
              Swap
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-[1400px] mx-auto px-4 md:px-6 py-6" role="main" aria-label="TOON format converter workspace">
        <ResizablePanelGroup 
          direction="horizontal" 
          className="h-[calc(100vh-10rem)] min-h-[540px] rounded-lg border"
        >
          {/* Input Panel */}
          <ResizablePanel defaultSize={50} minSize={30}>
            <Card className="h-full bg-card border-0">
              <CardHeader className="flex flex-row items-center justify-between py-3 px-4 border-b">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-medium text-muted-foreground">Input</span>
                  <select
                    value={inputFormat}
                    onChange={(e) => setInputFormat(e.target.value)}
                    className="text-xs bg-muted text-foreground px-2 py-1 rounded border-0 focus:ring-2 focus:ring-primary"
                    data-testid="input-format-select"
                  >
                    <option value="JSON">JSON</option>
                    <option value="YAML">YAML</option>
                    <option value="TOON">TOON</option>
                  </select>
                  <span className="text-xs text-muted-foreground" data-testid="input-char-count">
                    {input.length.toLocaleString()} chars
                  </span>
                </div>
                <div className="flex gap-2">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="sm" data-testid="templates-button">
                        <FileText className="w-4 h-4" />
                        Samples
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent>
                      <DropdownMenuItem onClick={() => loadSample('simple')} data-testid="load-sample-simple">
                        Simple Object
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => loadSample('array')} data-testid="load-sample-array">
                        Uniform Array
                      </DropdownMenuItem>
                      <DropdownMenuItem onClick={() => loadSample('nested')} data-testid="load-sample-nested">
                        Nested Structure
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".json,.yaml,.yml,.toon"
                    onChange={handleFileUpload}
                    className="hidden"
                    data-testid="upload-file-input"
                  />
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => fileInputRef.current?.click()}
                    data-testid="upload-button"
                  >
                    <Upload className="w-4 h-4" />
                    Upload
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <div data-testid="input-editor" className="h-[calc(100vh-15rem)]">
                  <Editor
                    height="100%"
                    defaultLanguage="json"
                    theme="vs-dark"
                    value={input}
                    onChange={(value) => setInput(value || '')}
                    options={{
                      fontFamily: 'Source Code Pro',
                      fontSize: 13,
                      wordWrap: 'on',
                      minimap: { enabled: false },
                      scrollBeyondLastLine: false,
                      cursorBlinking: 'smooth',
                      lineNumbers: 'on',
                      renderLineHighlight: 'all',
                      selectOnLineNumbers: true,
                    }}
                  />
                </div>
              </CardContent>
            </Card>
          </ResizablePanel>

          <ResizableHandle className="transition-shadow duration-150 hover:shadow-[0_0_0_2px_rgba(45,212,191,0.45)] w-1" />

          {/* Output Panel */}
          <ResizablePanel defaultSize={50} minSize={30}>
            <Card className="h-full bg-card border-0">
              <CardHeader className="flex flex-row items-center justify-between py-3 px-4 border-b">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-medium text-muted-foreground">Output</span>
                  <select
                    value={outputFormat}
                    onChange={(e) => setOutputFormat(e.target.value)}
                    className="text-xs bg-muted text-foreground px-2 py-1 rounded border-0 focus:ring-2 focus:ring-primary"
                    data-testid="output-format-select"
                  >
                    <option value="JSON">JSON</option>
                    <option value="YAML">YAML</option>
                    <option value="TOON">TOON</option>
                  </select>
                  <span className="text-xs text-muted-foreground" data-testid="output-char-count">
                    {output.length.toLocaleString()} chars
                  </span>
                  {conversionStatus.message && (
                    <span 
                      className={`text-xs ${
                        conversionStatus.type === 'success' 
                          ? 'text-primary' 
                          : conversionStatus.type === 'error' 
                          ? 'text-destructive' 
                          : 'text-muted-foreground'
                      }`}
                      data-testid="conversion-status"
                    >
                      {conversionStatus.message}
                    </span>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={handleCopy}
                    data-testid="copy-output-button"
                  >
                    <Copy className="w-4 h-4" />
                    Copy
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={handleDownload}
                    data-testid="download-output-button"
                  >
                    <Download className="w-4 h-4" />
                    Download
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="p-0">
                <div data-testid="output-editor" className="h-[calc(100vh-15rem)]">
                  <Editor
                    height="100%"
                    defaultLanguage="json"
                    theme="vs-dark"
                    value={output}
                    options={{
                      readOnly: true,
                      fontFamily: 'Source Code Pro',
                      fontSize: 13,
                      wordWrap: 'on',
                      minimap: { enabled: false },
                      scrollBeyondLastLine: false,
                      lineNumbers: 'on',
                      renderLineHighlight: 'all',
                    }}
                  />
                </div>
              </CardContent>
            </Card>
          </ResizablePanel>
        </ResizablePanelGroup>
      </main>

      {/* Status Bar */}
      <footer className="sticky bottom-0 border-t bg-card/80 backdrop-blur">
        <div
          className="max-w-[1400px] mx-auto px-4 md:px-6 h-10 flex items-center gap-4 text-xs text-muted-foreground"
          data-testid="status-bar"
        >
          <span aria-live="polite" data-testid="validation-summary">
            {validationStatus}
          </span>
          <span className="ml-auto">Ctrl+Shift+S: Swap | Ctrl+Shift+C: Copy</span>
        </div>
        <div className="max-w-[1400px] mx-auto px-4 md:px-6 pb-2 text-center text-xs text-muted-foreground">
          <p>
            Token-Oriented Object Notation (TOON) – Compact, human-readable, schema-aware JSON for LLM prompts.
            <br />
            <a href="https://github.com/toon-format/toon" className="ml-1" target="_blank" rel="noopener noreferrer">
              Learn more about TOON
            </a>
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
