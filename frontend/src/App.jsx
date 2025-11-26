import React, { useState, useEffect, useRef } from 'react'
import axios from 'axios'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './App.css'

// Component to render markdown with clickable citation references
function CitationMarkdown({ content, citations }) {
  // Replace citation references [1], [2], etc. with clickable spans before markdown parsing
  const processedContent = content.replace(
    /\[(\d+(?:[,-]\s*\d+)*)\]/g,
    (match, nums) => {
      const citationNums = nums.split(/[,-]/).map(n => parseInt(n.trim()));
      const firstNum = citationNums[0];
      return `[${nums}](citation:${firstNum})`;
    }
  );

  const handleCitationClick = (citationNum) => {
    const citationElement = document.querySelector(`.citation-item[data-index="${citationNum - 1}"]`);
    if (citationElement) {
      citationElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
      citationElement.style.backgroundColor = '#fff3cd';
      setTimeout(() => {
        citationElement.style.backgroundColor = '';
      }, 2000);
    }
  };

  return (
    <ReactMarkdown 
      remarkPlugins={[remarkGfm]}
      components={{
        // Style headers
        h1: ({node, ...props}) => <h1 className="research-h1" {...props} />,
        h2: ({node, ...props}) => <h2 className="research-h2" {...props} />,
        h3: ({node, ...props}) => <h3 className="research-h3" {...props} />,
        // Style citations as clickable links
        a: ({node, ...props}) => {
          // Check if it's a citation reference
          if (props.href && props.href.startsWith('citation:')) {
            const citationNum = parseInt(props.href.replace('citation:', ''));
            return (
              <span 
                className="citation-ref" 
                onClick={(e) => {
                  e.preventDefault();
                  handleCitationClick(citationNum);
                }}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    handleCitationClick(citationNum);
                  }
                }}
              >
                {props.children}
              </span>
            );
          }
          return <a {...props} className="research-link" target="_blank" rel="noopener noreferrer" />;
        },
        // Style code blocks
        code: ({node, inline, ...props}) => 
          inline ? <code className="inline-code" {...props} /> : <code className="code-block" {...props} />,
        // Style lists
        ul: ({node, ...props}) => <ul className="research-list" {...props} />,
        ol: ({node, ...props}) => <ol className="research-list" {...props} />,
        // Style blockquotes
        blockquote: ({node, ...props}) => <blockquote className="research-quote" {...props} />,
        // Style tables
        table: ({node, ...props}) => <table className="research-table" {...props} />,
      }}
    >
      {processedContent}
    </ReactMarkdown>
  );
}

// Use relative URLs to leverage Vite proxy, or use env var if set
const API_BASE = import.meta.env.VITE_API_URL || ''

function App() {
  const [sessions, setSessions] = useState([])
  const [currentSessionId, setCurrentSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [inputMessage, setInputMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [evidenceItems, setEvidenceItems] = useState([])
  const [toolsUsed, setToolsUsed] = useState([])
  const [citations, setCitations] = useState([])
  const [events, setEvents] = useState([])
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Start a new session
  const startNewSession = async () => {
    try {
      const response = await axios.post(`${API_BASE}/api/session/start`, {
        user_id: 'user_1',
        goal: 'Research assistant session'
      })
      const sessionId = response.data.session_id
      setCurrentSessionId(sessionId)
      setSessions([...sessions, { id: sessionId, name: `Session ${sessions.length + 1}` }])
      setMessages([])
      setEvidenceItems([])
      setToolsUsed([])
      setCitations([])
      setEvents([])
    } catch (error) {
      console.error('Failed to start session:', error)
      alert('Failed to start session. Please try again.')
    }
  }

  // Load session history
  const loadSessionHistory = async (sessionId) => {
    try {
      const response = await axios.get(`${API_BASE}/api/session/${sessionId}/history`)
      const history = response.data.history || []
      setMessages(history.map(msg => ({
        role: msg.role,
        content: msg.content,
        timestamp: msg.timestamp,
        metadata: msg.metadata
      })))
      
      // Extract evidence, tools, citations from last message metadata
      const lastMessage = history[history.length - 1]
      if (lastMessage?.metadata) {
        setEvidenceItems(lastMessage.metadata.evidence_items || [])
        setToolsUsed(lastMessage.metadata.tools_used || [])
        setCitations(lastMessage.metadata.citations || [])
      }
    } catch (error) {
      console.error('Failed to load session history:', error)
    }
  }

  // Send a message
  const sendMessage = async () => {
    if (!inputMessage.trim() || !currentSessionId) return

    const userMessage = inputMessage.trim()
    setInputMessage('')
    setIsLoading(true)

    // Add user message to UI
    const newUserMessage = {
      role: 'user',
      content: userMessage,
      timestamp: new Date().toISOString()
    }
    setMessages([...messages, newUserMessage])

    try {
      const response = await axios.post(
        `${API_BASE}/api/session/${currentSessionId}/message`,
        {
          message: userMessage,
          mode: 'literature_review'
        }
      )

      // Add assistant response
      const assistantMessage = {
        role: 'assistant',
        content: response.data.reply,
        timestamp: new Date().toISOString(),
        metadata: {
          events: response.data.events,
          tools_used: response.data.tools_used,
          evidence_items: response.data.evidence_items,
          citations: response.data.citations || []
        }
      }
      setMessages([...messages, newUserMessage, assistantMessage])

      // Update evidence panel
      setEvidenceItems(response.data.evidence_items || [])
      setToolsUsed(response.data.tools_used || [])
      setCitations(response.data.citations || [])
      setEvents(response.data.events || [])

    } catch (error) {
      console.error('Failed to send message:', error)
      const errorMessage = {
        role: 'assistant',
        content: `Error: ${error.response?.data?.detail || error.message}`,
        timestamp: new Date().toISOString()
      }
      setMessages([...messages, newUserMessage, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  // Handle session selection
  const handleSessionSelect = (sessionId) => {
    setCurrentSessionId(sessionId)
    loadSessionHistory(sessionId)
  }

  return (
    <div className="app">
      {/* Left Panel: Sessions */}
      <div className="left-panel">
        <div className="panel-header">
          <h2>Sessions</h2>
          <button onClick={startNewSession} className="btn-primary">
            + New Session
          </button>
        </div>
        <div className="sessions-list">
          {sessions.map(session => (
            <div
              key={session.id}
              className={`session-item ${currentSessionId === session.id ? 'active' : ''}`}
              onClick={() => handleSessionSelect(session.id)}
            >
              {session.name}
            </div>
          ))}
          {sessions.length === 0 && (
            <div className="empty-state">
              <p>No sessions yet. Start a new session to begin.</p>
            </div>
          )}
        </div>
      </div>

      {/* Center Panel: Chat */}
      <div className="center-panel">
        <div className="panel-header">
          <h2>Research Assistant</h2>
          {currentSessionId && (
            <span className="session-id">Session: {currentSessionId.slice(0, 8)}...</span>
          )}
        </div>
        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="empty-chat">
              <p>Start a conversation by asking a research question.</p>
              <p className="hint">Example: "What is the evidence for metformin in diabetes?"</p>
            </div>
          )}
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-header">
                <strong>{msg.role === 'user' ? 'You' : 'Assistant'}</strong>
                <span className="timestamp">
                  {new Date(msg.timestamp).toLocaleTimeString()}
                </span>
              </div>
              <div className="message-content">
                {msg.role === 'assistant' ? (
                  <CitationMarkdown 
                    content={msg.content} 
                    citations={msg.metadata?.citations || []}
                  />
                ) : (
                  msg.content
                )}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="message assistant">
              <div className="message-content">
                <span className="loading">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
        <div className="chat-input">
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
            placeholder={currentSessionId ? "Ask a research question..." : "Start a session first"}
            disabled={!currentSessionId || isLoading}
          />
          <button
            onClick={sendMessage}
            disabled={!currentSessionId || isLoading || !inputMessage.trim()}
            className="btn-send"
          >
            Send
          </button>
        </div>
      </div>

      {/* Right Panel: Evidence & Tools */}
      <div className="right-panel">
        <div className="panel-header">
          <h2>Evidence & Tools</h2>
        </div>
        <div className="evidence-content">
          {/* Tools Used */}
          <div className="section">
            <h3>Tools Used</h3>
            {toolsUsed.length > 0 ? (
              <ul className="tools-list">
                {toolsUsed.map((tool, idx) => (
                  <li key={idx} className="tool-item">
                    <strong>{tool.tool}</strong>
                    <span className={`status ${tool.status}`}>{tool.status}</span>
                    {tool.results && <span className="results">{tool.results} results</span>}
                    {tool.items && <span className="results">{tool.items} items</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="empty">No tools used yet</p>
            )}
          </div>

          {/* Events */}
          {events.length > 0 && (
            <div className="section">
              <h3>Events</h3>
              <ul className="events-list">
                {events.map((event, idx) => (
                  <li key={idx} className="event-item">
                    <strong>{event.agent}</strong>: {event.type}
                    {event.papers_found && <span> ({event.papers_found} papers)</span>}
                    {event.items_extracted && <span> ({event.items_extracted} items)</span>}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Evidence Items */}
          <div className="section">
            <h3>Evidence Items</h3>
            {evidenceItems.length > 0 ? (
              <div className="evidence-list">
                {evidenceItems.slice(0, 5).map((item, idx) => (
                  <div key={idx} className="evidence-item">
                    <div className="evidence-header">
                      <strong>{item.study_type || 'Study'}</strong>
                      {item.sample_size && <span className="sample-size">n={item.sample_size}</span>}
                    </div>
                    {item.key_results && (
                      <p className="evidence-results">{item.key_results.substring(0, 150)}...</p>
                    )}
                  </div>
                ))}
                {evidenceItems.length > 5 && (
                  <p className="more-items">+ {evidenceItems.length - 5} more items</p>
                )}
              </div>
            ) : (
              <p className="empty">No evidence items yet</p>
            )}
          </div>

          {/* Citations */}
          <div className="section">
            <h3>Citations</h3>
            {citations.length > 0 ? (
              <ul className="citations-list">
                {citations.slice(0, 10).map((citation, idx) => (
                  <li key={idx} className="citation-item" data-index={idx}>
                    <div className="citation-number">[{idx + 1}]</div>
                    <div className="citation-content">
                      <div className="citation-title">{citation.title || citation.id}</div>
                      <div className="citation-meta">
                        {citation.authors && citation.authors.length > 0 && (
                          <span>{citation.authors[0]} et al.</span>
                        )}
                        {citation.year && <span>{citation.year}</span>}
                      </div>
                      {citation.link && (
                        <a href={citation.link} target="_blank" rel="noopener noreferrer" className="citation-link">
                          View on PubMed →
                        </a>
                      )}
                    </div>
                  </li>
                ))}
                {citations.length > 5 && (
                  <p className="more-items">+ {citations.length - 5} more citations</p>
                )}
              </ul>
            ) : (
              <p className="empty">No citations yet</p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default App

