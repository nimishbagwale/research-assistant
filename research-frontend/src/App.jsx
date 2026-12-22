import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Plus, History, Settings, Sun, Moon, Download, Keyboard, MessageSquare } from 'lucide-react';
import { SettingsProvider, useSettings } from './settings/SettingsContext.jsx';
import SettingsPanel from './settings/SettingsPanel.jsx';
import { buildExport, downloadFile } from './settings/exporters.js';
import { MODES, getMode, payloadFor, toolDefaults } from './scholar/modes.js';
import { runScholarTool, sourcesFromPapers } from './scholar/scholarApi.js';
import { apiRequest, extractSources, getUserId, timeLabel } from './api/http.js';
import Cursor from './fx/Cursor.jsx';
import Intro from './fx/Intro.jsx';
import { motionOn } from './fx/motion.js';
import TopBar from './ui/TopBar.jsx';
import Welcome from './ui/Welcome.jsx';
import Conversation from './ui/Conversation.jsx';
import Composer from './ui/Composer.jsx';
import InsightPanel, { STEP_ORDER } from './ui/InsightPanel.jsx';
import HistoryDrawer from './ui/HistoryDrawer.jsx';
import CommandPalette from './ui/CommandPalette.jsx';
import Toast from './ui/Toast.jsx';

const freshSteps = () => STEP_ORDER.reduce((all, id) => ({ ...all, [id]: 'pending' }), {});

function Shell() {
  const { settings, resolved, set, reset } = useSettings();
  const [sessions, setSessions] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [running, setRunning] = useState(false);
  const [toast, setToast] = useState(null);
  const [panel, setPanel] = useState('none');
  const [palette, setPalette] = useState(false);
  const [sources, setSources] = useState([]);
  const [stepsState, setStepsState] = useState(freshSteps);
  const [modeId, setModeId] = useState(settings.defaultTool);
  const [tool, setTool] = useState(() => toolDefaults(settings));
  const [flash, setFlash] = useState(false);
  const [intro, setIntro] = useState(
    () => settings.intro && resolved.motion !== 'reduced' && !sessionStorage.getItem('ra.intro'),
  );

  const inputRef = useRef(null);
  const stageRef = useRef(null);
  const lastDoneRef = useRef(-1);
  const wasRunning = useRef(false);
  const live = useRef({});

  const notify = useCallback((message, tone = 'ok') => setToast({ message, tone, id: Date.now() }), []);
  const closeToast = useCallback(() => setToast(null), []);

  useEffect(() => { setModeId(settings.defaultTool); }, [settings.defaultTool]);
  useEffect(() => { setTool(toolDefaults(settings)); }, [settings.explainLevel, settings.citationStyle, settings.listSize]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { void loadHistory(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const finished = wasRunning.current && !running;
    wasRunning.current = running;
    if (!finished) return undefined;
    setFlash(true);
    const timer = setTimeout(() => setFlash(false), 800);
    return () => clearTimeout(timer);
  }, [running]);

  useEffect(() => {
    if (!settings.autoScroll || !messages.length || !stageRef.current) return;
    stageRef.current.scrollTo({ top: stageRef.current.scrollHeight, behavior: motionOn() ? 'smooth' : 'auto' });
  }, [messages, settings.autoScroll]);

  function resetSteps() {
    lastDoneRef.current = -1;
    setStepsState(freshSteps());
  }

  function markDone(stepId) {
    const index = STEP_ORDER.indexOf(stepId);
    if (index === -1) return;
    setStepsState((previous) => {
      const next = { ...previous };
      for (let i = lastDoneRef.current + 1; i < index; i += 1) {
        if (next[STEP_ORDER[i]] !== 'done') next[STEP_ORDER[i]] = 'skipped';
      }
      next[stepId] = 'done';
      const after = STEP_ORDER[index + 1];
      if (after && next[after] !== 'done') next[after] = 'active';
      return next;
    });
    lastDoneRef.current = index;
  }

  function finishSteps() {
    setStepsState((previous) => {
      const next = { ...previous };
      STEP_ORDER.forEach((id) => { if (next[id] !== 'done') next[id] = 'skipped'; });
      return next;
    });
  }

  async function loadHistory() {
    try {
      const response = await apiRequest(`/history?user_id=${encodeURIComponent(getUserId())}`);
      if (!response.ok) throw new Error('Could not load history');
      const data = await response.json();
      const loaded = (data.sessions ?? []).map((session, index) => {
        const id = session.id ?? session.session_id ?? `history-${index}`;
        const history = session.messages ?? session.history ?? session.chat_history ?? [];
        return {
          id,
          title: session.title ?? session.name ?? `Research session ${index + 1}`,
          date: session.date ?? '',
          status: 'Completed',
          messages: history.flatMap((message, messageIndex) => [
            { id: `${id}-u-${messageIndex}`, sender: 'user', text: message.user_query ?? message.query ?? message.question ?? '', time: '' },
            { id: `${id}-a-${messageIndex}`, sender: 'agent', text: message.assistant_response ?? message.response ?? message.answer ?? '', time: '', isReport: true },
          ]),
        };
      });
      setSessions(loaded);
    } catch {
      notify('The research server is not reachable right now.', 'error');
    }
  }

  function selectSession(session) {
    setActiveId(session.id);
    setMessages(session.messages);
    const lastAnswer = [...session.messages].reverse().find((message) => message.sender === 'agent');
    setSources(lastAnswer ? extractSources(lastAnswer.text) : []);
    resetSteps();
    setPanel('none');
  }

  async function newSession() {
    let id;
    try {
      const response = await apiRequest('/session/new', { method: 'POST', body: JSON.stringify({ user_id: getUserId() }) });
      id = (await response.json()).session_id;
    } catch {
      id = `local-${Date.now()}`;
    }
    setSessions((previous) => [{ id, title: 'New Research', date: new Date().toLocaleDateString(), status: 'In Progress', messages: [] }, ...previous]);
    setActiveId(id);
    setMessages([]);
    setSources([]);
    setModeId(settings.defaultTool);
    resetSteps();
    setPanel('none');
    stageRef.current?.scrollTo({ top: 0 });
    inputRef.current?.focus();
  }

  async function deleteSession(id) {
    try { await apiRequest(`/session/${encodeURIComponent(id)}`, { method: 'DELETE' }); } catch { /* the server copy may already be gone */ }
    const remaining = sessions.filter((session) => session.id !== id);
    setSessions(remaining);
    if (activeId === id) {
      setActiveId(remaining[0]?.id ?? null);
      setMessages(remaining[0]?.messages ?? []);
    }
  }

  async function clearHistory() {
    try { await apiRequest('/clear', { method: 'POST' }); } catch { /* ignore */ }
    setSessions([]);
    setActiveId(null);
    setMessages([]);
    setSources([]);
    setPanel('none');
    notify('History cleared.');
  }

  async function startTurn(label) {
    let sessionId = activeId;
    const userMessage = { id: `u-${Date.now()}`, sender: 'user', text: label, time: timeLabel() };
    if (!sessionId) {
      try {
        const response = await apiRequest('/session/new', { method: 'POST', body: JSON.stringify({ user_id: getUserId() }) });
        sessionId = (await response.json()).session_id;
      } catch { sessionId = `local-${Date.now()}`; }
      const session = { id: sessionId, title: label.slice(0, 44), date: new Date().toLocaleDateString(), status: 'In Progress', messages: [userMessage] };
      setSessions((previous) => [session, ...previous]);
      setActiveId(sessionId);
    } else {
      setSessions((previous) => previous.map((session) => (session.id === sessionId
        ? { ...session, status: 'In Progress', title: session.title === 'New Research' ? label.slice(0, 44) : session.title, messages: [...session.messages, userMessage] }
        : session)));
    }
    return { sessionId, userMessage };
  }

  function completeTurn(sessionId, finished) {
    setSessions((previous) => previous.map((session) => (session.id === sessionId
      ? { ...session, status: 'Completed', messages: [...session.messages, finished] }
      : session)));
  }

  async function streamChat(payload, agentId) {
    const response = await apiRequest('/chat/stream', { method: 'POST', body: JSON.stringify(payload) });
    if (!response.ok || !response.body) throw new Error('Streaming unavailable');
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let finalText = '';
    for (;;) {
      const result = await reader.read();
      buffer += decoder.decode(result.value ?? new Uint8Array(), { stream: !result.done });
      const lines = buffer.split('\n');
      buffer = lines.pop() ?? '';
      for (const line of lines) {
        if (!line.trim()) continue;
        let event;
        try { event = JSON.parse(line); } catch { continue; }
        if (event.event === 'done' && event.step) markDone(event.step);
        if (event.event === 'final') {
          finalText = event.text ?? '';
          finishSteps();
          setMessages((previous) => previous.map((m) => (m.id === agentId ? { ...m, text: finalText, isStreaming: false } : m)));
        }
        if (event.event === 'error') throw new Error(event.message ?? 'Research failed');
      }
      if (result.done) break;
    }
    return finalText;
  }

  async function plainChat(payload, agentId) {
    const response = await apiRequest('/chat', { method: 'POST', body: JSON.stringify(payload) });
    if (!response.ok) throw new Error('Research failed');
    const finalText = (await response.json()).response ?? '';
    finishSteps();
    setMessages((previous) => previous.map((m) => (m.id === agentId ? { ...m, text: finalText, isStreaming: false } : m)));
    return finalText;
  }

  async function submitWeb(query) {
    setInput('');
    setRunning(true);
    setSources([]);
    resetSteps();
    const { sessionId, userMessage } = await startTurn(query);
    const agentId = `a-${Date.now()}`;
    const placeholder = { id: agentId, sender: 'agent', text: '', time: timeLabel(), isReport: true, isStreaming: true };
    setMessages((previous) => [...previous, userMessage, placeholder]);
    const payload = { query, session_id: sessionId, mode: settings.depth, papers: settings.papers, language: settings.language, user_id: getUserId() };

    let finalText = null;
    try {
      if (!settings.stream) throw new Error('Streaming is turned off');
      finalText = await streamChat(payload, agentId);
    } catch {
      try {
        finalText = await plainChat(payload, agentId);
      } catch (error) {
        notify(error instanceof Error ? error.message : 'Research could not be completed.', 'error');
        setMessages((previous) => previous.map((m) => (m.id === agentId ? { ...m, text: 'I could not reach the research service. Please try again in a moment.', isError: true, isStreaming: false } : m)));
      }
    }
    if (finalText !== null) {
      const found = extractSources(finalText);
      if (found.length) setSources(found);
      completeTurn(sessionId, { ...placeholder, text: finalText, isStreaming: false });
    }
    setRunning(false);
  }

  async function submitScholar(query, mode, overrides = {}, label = query, fromComposer = true) {
    if (running) return;
    if (fromComposer) setInput('');
    setRunning(true);
    setSources([]);
    const { sessionId, userMessage } = await startTurn(label);
    const agentId = `a-${Date.now()}`;
    const placeholder = { id: agentId, sender: 'agent', text: '', time: timeLabel(), scholarPending: mode.id };
    setMessages((previous) => [...previous, userMessage, placeholder]);
    try {
      const data = await runScholarTool(payloadFor(mode, query, { ...tool, ...overrides }, sessionId, getUserId()));
      const finished = { ...placeholder, scholarPending: null, text: data.markdown, scholar: data, scholarInput: query, scholarMode: mode.id };
      setMessages((previous) => previous.map((m) => (m.id === agentId ? finished : m)));
      setSources(sourcesFromPapers(data.papers));
      completeTurn(sessionId, finished);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'That did not work. Please try again.';
      notify(message, 'error');
      if (fromComposer) setInput(query);
      setMessages((previous) => previous.map((m) => (m.id === agentId ? { ...m, scholarPending: null, text: message, isError: true } : m)));
      setSessions((previous) => previous.map((s) => (s.id === sessionId ? { ...s, status: 'Completed' } : s)));
    }
    setRunning(false);
  }

  function submit() {
    const query = input.trim();
    if (!query || running) return;
    const mode = getMode(modeId);
    if (mode.scholar) void submitScholar(query, mode);
    else void submitWeb(query);
  }

  function retryLevel(message, level) {
    const label = `${message.scholarInput.slice(0, 120)} (${level} level)`;
    void submitScholar(message.scholarInput, getMode(message.scholarMode), { level }, label, false);
  }

  function pickTool(id) {
    setModeId(id);
    inputRef.current?.focus();
  }

  const toggleTheme = () => set('theme', resolved.theme === 'dark' ? 'light' : 'dark');

  function exportChats(format) {
    if (!sessions.length) return;
    downloadFile(buildExport(sessions, format));
    notify(`Exported ${sessions.length} chat${sessions.length === 1 ? '' : 's'}.`);
  }

  function resetSettings() {
    reset();
    notify('Settings reset to defaults.');
  }

  live.current = { newSession, toggleTheme, setPanel, setPalette };
  useEffect(() => {
    const typing = (target) => target instanceof HTMLElement && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName));
    const onKey = (event) => {
      const actions = live.current;
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); actions.setPalette((open) => !open); }
      else if (event.altKey && event.code === 'KeyN') { event.preventDefault(); void actions.newSession(); }
      else if (event.altKey && event.code === 'KeyT') { event.preventDefault(); actions.toggleTheme(); }
      else if (event.altKey && event.code === 'Comma') { event.preventDefault(); actions.setPanel('settings'); }
      else if (event.key === '/' && !typing(event.target) && !event.metaKey && !event.ctrlKey) { event.preventDefault(); inputRef.current?.focus(); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const commands = useMemo(() => {
    const items = [
      { id: 'new', label: 'New chat', group: 'Actions', icon: Plus, run: () => void newSession() },
      { id: 'history', label: 'Open history', group: 'Actions', icon: History, run: () => setPanel('history') },
      { id: 'settings', label: 'Open settings', group: 'Actions', icon: Settings, run: () => setPanel('settings') },
      { id: 'theme', label: resolved.theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme', group: 'Actions', icon: resolved.theme === 'dark' ? Sun : Moon, hint: 'appearance', run: toggleTheme },
      { id: 'focus', label: 'Focus the input', group: 'Actions', icon: Keyboard, run: () => inputRef.current?.focus() },
      { id: 'export-md', label: 'Export chats as Markdown', group: 'Data', icon: Download, run: () => exportChats('markdown') },
      { id: 'export-json', label: 'Export chats as JSON', group: 'Data', icon: Download, run: () => exportChats('json') },
      ...MODES.map((mode) => ({ id: `mode-${mode.id}`, label: `Use ${mode.label}`, group: 'Tools', icon: mode.icon, hint: mode.description, run: () => pickTool(mode.id) })),
      ...sessions.slice(0, 25).map((session) => ({ id: `chat-${session.id}`, label: session.title, group: 'Chats', icon: MessageSquare, run: () => selectSession(session) })),
    ];
    return items;
  }, [sessions, resolved.theme]); // eslint-disable-line react-hooks/exhaustive-deps

  const mode = getMode(modeId);
  const doneCount = STEP_ORDER.filter((id) => stepsState[id] === 'done' || stepsState[id] === 'skipped').length;
  const webRunning = running && !mode.scholar;
  const progress = flash ? 100 : webRunning && settings.stream ? Math.max(8, (doneCount / STEP_ORDER.length) * 100) : 0;
  const indeterminate = running && !flash && (mode.scholar || !settings.stream);
  const currentSession = sessions.find((session) => session.id === activeId);

  return (
    <div className="app" data-panel={settings.insightPanel ? 'on' : 'off'}>
      <a className="skip" href="#main">Skip to content</a>
      {intro && <Intro onDone={() => { sessionStorage.setItem('ra.intro', '1'); setIntro(false); }} />}
      <Cursor enabled={settings.cursor} />
      <TopBar
        progress={progress}
        indeterminate={indeterminate}
        dark={resolved.theme === 'dark'}
        onNew={() => void newSession()}
        onHistory={() => setPanel('history')}
        onSettings={() => setPanel('settings')}
        onTheme={toggleTheme}
        onPalette={() => setPalette(true)}
      />
      <div className="workspace">
        <main className="stage" id="main" ref={stageRef}>
          <div className="stage-inner">
            <Welcome started={messages.length > 0} title={currentSession?.title ?? 'Your research'} onPick={pickTool} />
            <Conversation messages={messages} running={running} timestamps={settings.timestamps} onLevel={retryLevel} />
          </div>
          <Composer
            value={input}
            onChange={setInput}
            onSubmit={submit}
            running={running}
            modeId={modeId}
            onMode={setModeId}
            tool={tool}
            onTool={(patch) => setTool((previous) => ({ ...previous, ...patch }))}
            inputRef={inputRef}
            sendKey={settings.sendKey}
          />
        </main>
        {settings.insightPanel && <InsightPanel running={running} modeId={modeId} stepsState={stepsState} sources={sources} />}
      </div>

      <HistoryDrawer
        open={panel === 'history'}
        onClose={() => setPanel('none')}
        sessions={sessions}
        activeId={activeId}
        onSelect={selectSession}
        onDelete={(id) => void deleteSession(id)}
        onClearAll={() => void clearHistory()}
        confirmDelete={settings.confirmDelete}
      />
      <SettingsPanel
        open={panel === 'settings'}
        onClose={() => setPanel('none')}
        sessionCount={sessions.length}
        onExport={exportChats}
        onClearHistory={() => void clearHistory()}
        onReset={resetSettings}
        confirmDelete={settings.confirmDelete}
      />
      <CommandPalette open={palette} onClose={() => setPalette(false)} commands={commands} />
      <Toast toast={toast} onClose={closeToast} />
    </div>
  );
}

export default function App() {
  return (
    <SettingsProvider>
      <Shell />
    </SettingsProvider>
  );
}