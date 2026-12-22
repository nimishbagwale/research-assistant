const clean = (messages) => messages.filter((message) => !message.scholarPending && message.text);

export function buildExport(sessions, format) {
  const stamp = new Date().toISOString().slice(0, 10);
  if (format === 'json') {
    const data = {
      app: 'Research Assistant',
      exportedAt: new Date().toISOString(),
      sessions: sessions.map((session) => ({
        title: session.title,
        date: session.date,
        messages: clean(session.messages).map((message) => ({
          role: message.sender === 'user' ? 'user' : 'assistant',
          time: message.time,
          text: message.text,
        })),
      })),
    };
    return { filename: `research-assistant-${stamp}.json`, mime: 'application/json', content: JSON.stringify(data, null, 2) };
  }
  const content = sessions
    .map((session) => {
      const turns = clean(session.messages).map(
        (message) => `**${message.sender === 'user' ? 'You' : 'Research Desk'}**${message.time ? ` (${message.time})` : ''}\n\n${message.text}`,
      );
      return `# ${session.title}\n\n${turns.join('\n\n---\n\n')}`;
    })
    .join('\n\n\n');
  return { filename: `research-assistant-${stamp}.md`, mime: 'text/markdown', content };
}

export function downloadFile({ filename, mime, content }) {
  const url = URL.createObjectURL(new Blob([content], { type: `${mime};charset=utf-8` }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function storageUsage() {
  let characters = 0;
  try {
    for (let index = 0; index < localStorage.length; index += 1) {
      const key = localStorage.key(index) ?? '';
      characters += key.length + (localStorage.getItem(key)?.length ?? 0);
    }
  } catch {
    return 0;
  }
  return characters * 2;
}

export function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}