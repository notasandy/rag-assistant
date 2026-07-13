import { useState, useEffect, useRef } from "react";

const API = "http://localhost:8000";
const STORAGE_KEY = "rag_conversations";

const DEMO_SUGGESTIONS = [
  "Как работает kube-scheduler?",
  "Что такое Ingress и зачем нужен контроллер?",
  "Чем PersistentVolume отличается от PVC?",
];

const newConv = () => ({
  id: Date.now().toString(),
  title: "Новый диалог",
  date: "сейчас",
  messages: [],
});

const fileName = (p) => p.split("/").pop();

export default function App() {
  const [conversations, setConversations] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    const parsed = saved ? JSON.parse(saved) : [];
    return parsed.length ? parsed : [newConv()];
  });
  const [activeId, setActiveId] = useState(null);
  const [view, setView] = useState("chat");
  const [demo, setDemo] = useState(true);
  const [kb, setKb] = useState("демо · Kubernetes");
  const [docs, setDocs] = useState([
    { name: "kubernetes docs", status: "Проиндексирован", chunks: 3964, size: "—", date: "демо" },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  // модалка загрузки
  const [modalOpen, setModalOpen] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [pending, setPending] = useState(null); // выбранный File
  const [displayName, setDisplayName] = useState("");

  const bottomRef = useRef(null);
  const active = conversations.find((c) => c.id === activeId) || conversations[0];

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
  }, [conversations]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [active?.messages]);

  function patchActive(updater, title) {
    setConversations((cs) =>
      cs.map((c) =>
        c.id === active.id
          ? { ...c, messages: updater(c.messages), title: title ?? c.title }
          : c
      )
    );
  }

  function startNewDialog() {
    const c = newConv();
    setConversations((cs) => [c, ...cs]);
    setActiveId(c.id);
    setView("chat");
  }

  function deleteConversation(id) {
    setConversations((cs) => {
      const next = cs.filter((c) => c.id !== id);
      return next.length ? next : [newConv()]; // не остаёмся с пустым списком
    });
    if (id === active.id) setActiveId(null); // активный удалили — переключимся на первый
  }

  async function send(preset) {
    const text = (preset ?? input).trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    setView("chat");

    const title = active.messages.length === 0 ? text.slice(0, 40) : active.title;
    patchActive(
      (m) => [...m, { role: "user", text }, { role: "assistant", text: "", sources: [], loading: true }],
      title
    );

    try {
      const res = await fetch(`${API}/ask/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const sources = JSON.parse(res.headers.get("X-Sources") || "[]");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let acc = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        acc += decoder.decode(value, { stream: true });
        patchActive((m) => {
          const copy = [...m];
          copy[copy.length - 1] = { role: "assistant", text: acc, sources, loading: false };
          return copy;
        });
      }
    } catch {
      patchActive((m) => {
        const copy = [...m];
        copy[copy.length - 1] = { role: "assistant", text: "⚠️ Ошибка соединения с сервером.", sources: [], loading: false };
        return copy;
      });
    } finally {
      setBusy(false);
    }
  }

  // ----- загрузка -----
  function openModal() {
    setPending(null);
    setDisplayName("");
    setDragOver(false);
    setModalOpen(true);
  }

  function pickFile(file) {
    if (!file) return;
    setPending(file);
    if (!displayName) setDisplayName(file.name);
  }

  async function submitUpload() {
    if (!pending || busy) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", pending);
      form.append("name", displayName || pending.name);
      const res = await fetch(`${API}/upload`, { method: "POST", body: form });
      const data = await res.json();
      if (res.ok) {
        setDemo(false);
        setKb(data.filename);
        setDocs([
          {
            name: data.filename,
            status: "Проиндексирован",
            chunks: data.chunks,
            size: `${(pending.size / 1024).toFixed(0)} КБ`,
            date: "только что",
          },
        ]);
        setModalOpen(false);
        startNewDialog();
      } else {
        alert(data.detail || "Не удалось загрузить файл");
      }
    } catch {
      alert("Ошибка загрузки файла");
    } finally {
      setBusy(false);
    }
  }

  const empty = active.messages.length === 0;

  return (
    <div className="layout">
      {/* ---------- Sidebar ---------- */}
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">R</div>
          <div>
            <div className="brand-name">RAG Ассистент</div>
            <div className="brand-sub">{kb}</div>
          </div>
        </div>

        <button className="new-btn" onClick={startNewDialog}>+ Новый диалог</button>

        <nav className="nav">
          <button className={`nav-item ${view === "chat" ? "active" : ""}`} onClick={() => setView("chat")}>Чат</button>
          <button className={`nav-item ${view === "docs" ? "active" : ""}`} onClick={() => setView("docs")}>
            Документы <span className="badge">{docs.length}</span>
          </button>
        </nav>

        <div className="history-label">История</div>
        <div className="history">
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`hist-item ${c.id === active.id ? "active" : ""}`}
              onClick={() => { setActiveId(c.id); setView("chat"); }}
            >
              <span className="hist-title">{c.title}</span>
              <span className="hist-date">{c.date}</span>
              <button
                className="hist-del"
                title="Удалить диалог"
                onClick={(e) => { e.stopPropagation(); deleteConversation(c.id); }}
              >
                ×
              </button>
            </div>
          ))}
        </div>

        <div className="side-footer">
          <div className="status"><span className="dot" /> qdrant · подключено</div>
          <div className="status-sub">groq / gpt-oss-20b</div>
        </div>
      </aside>

      {/* ---------- Main ---------- */}
      <main className="main">
        <header className="topbar">
          <span className="topbar-title">{view === "docs" ? "Документы" : active.title}</span>
          <div className="pills">
            <span className="pill">Qdrant + BM25 · RRF · top-5</span>
            <span className="pill">gpt-oss-20b</span>
          </div>
        </header>

        {view === "docs" ? (
          <div className="docs-view">
            <div className="docs-head">
              <div>
                <h3>Документы</h3>
                <p className="docs-sub">База знаний, по которой отвечает ассистент.</p>
              </div>
              <button className="upload-doc" onClick={openModal}>Загрузить документ</button>
            </div>
            <table className="docs-table">
              <thead>
                <tr><th>Имя</th><th>Статус</th><th>Чанков</th><th>Размер</th><th>Добавлен</th></tr>
              </thead>
              <tbody>
                {docs.map((d, i) => (
                  <tr key={i}>
                    <td>📄 {d.name}</td>
                    <td><span className="status-ok">{d.status}</span></td>
                    <td>{d.chunks}</td>
                    <td>{d.size}</td>
                    <td>{d.date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="docs-foot">эмбеддинги: paraphrase-multilingual-MiniLM-L12-v2 · 384 dim · cosine</div>
          </div>
        ) : empty ? (
          <div className="welcome">
            <div className="welcome-logo">R</div>
            <h2>Чат с вашими документами</h2>
            <p className="welcome-sub">
              Ответ строится только на загруженных документах — всегда со ссылками на источники.
              {demo
                ? " Сейчас для примера загружена документация Kubernetes — спросите про неё или загрузите свой файл."
                : ` Загружено: «${docs[0]?.name}».`}
            </p>
            {demo ? (
              <div className="chips">
                {DEMO_SUGGESTIONS.map((s) => (
                  <button key={s} className="chip" onClick={() => send(s)}>{s}</button>
                ))}
              </div>
            ) : (
              <p className="welcome-hint">Задайте любой вопрос по документу.</p>
            )}
          </div>
        ) : (
          <div className="chat">
            {active.messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>
                <div className="bubble">
                  {m.role === "assistant" && m.loading && !m.text ? (
                    <div className="stage"><span className="spinner" /> поиск по базе…</div>
                  ) : (
                    m.text
                  )}
                  {m.role === "assistant" && m.sources?.length > 0 && (
                    <div className="src-block">
                      <div className="src-head">Источники · {m.sources.length}</div>
                      {m.sources.map((s) => (
                        <div key={s.n} className="src-card">
                          <div className="src-top">
                            <span className="src-path">{s.n}. {fileName(s.path)}</span>
                            <span className="src-score">{s.score}</span>
                          </div>
                          <div className="src-preview">{s.preview}…</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        )}

        {view !== "docs" && (
          <div className="composer-wrap">
            <div className="composer">
              <button className="attach" title="Загрузить документ" onClick={openModal}>+</button>
              <input
                className="composer-input"
                value={input}
                placeholder="Спросите свои документы…"
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && send()}
                disabled={busy}
              />
              <button className="send" onClick={() => send()} disabled={busy}>↑</button>
            </div>
            <div className="composer-foot">Ответы опираются только на проиндексированные документы · Enter — отправить</div>
          </div>
        )}
      </main>

      {/* ---------- Модалка загрузки ---------- */}
      {modalOpen && (
        <div className="modal-overlay" onClick={() => setModalOpen(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-head">
              <h3>Загрузка документа</h3>
              <button className="modal-x" onClick={() => setModalOpen(false)}>×</button>
            </div>
            <p className="modal-sub">Файл будет разбит на чанки, векторизован и добавлен в индекс.</p>

            <label
              className={`dropzone ${dragOver ? "over" : ""}`}
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => { e.preventDefault(); setDragOver(false); pickFile(e.dataTransfer.files[0]); }}
            >
              <div className="dz-icon">↑</div>
              {pending ? (
                <div className="dz-file">📄 {pending.name}</div>
              ) : (
                <>
                  <div className="dz-text">Перетащите файл сюда или <span className="dz-link">выберите</span></div>
                  <div className="dz-hint">PDF · DOCX · MD · TXT — до 100 МБ</div>
                </>
              )}
              <input type="file" accept=".pdf,.docx,.md,.txt" hidden onChange={(e) => pickFile(e.target.files[0])} />
            </label>

            <label className="field-label">Отображаемое имя</label>
            <input
              className="field-input"
              value={displayName}
              placeholder="Имя документа (показывается в источниках)"
              onChange={(e) => setDisplayName(e.target.value)}
            />

            <div className="modal-actions">
              <button className="btn-ghost" onClick={() => setModalOpen(false)}>Отмена</button>
              <button className="btn-primary" onClick={submitUpload} disabled={!pending || busy}>
                {busy ? "Загрузка…" : "Загрузить"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
