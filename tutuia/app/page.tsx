'use client';

import { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import {
  Plus,
  Paperclip,
  Bot,
  User,
  Sparkles
} from 'lucide-react';

const API_URL = 'http://localhost:8000';

export default function PremiumAIChat() {

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [mensagem, setMensagem] = useState('');
  const [loading, setLoading] = useState(false);

  const [messages, setMessages] = useState<any[]>([]);

  const [conversations, setConversations] = useState<any[]>([]);

  const [currentConversationId, setCurrentConversationId] =
    useState<number | null>(null);

  const [selectedFile, setSelectedFile] =
    useState<File | null>(null);

  const fileInputRef =
    useRef<HTMLInputElement>(null);

  // =====================================================
  // AUTO SCROLL
  // =====================================================

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth'
    });
  }, [messages]);

  // =====================================================
  // LOAD CONVERSATIONS
  // =====================================================

  const loadConversations = async () => {
    try {

      const response = await fetch(
        `${API_URL}/conversations`
      );

      const data = await response.json();

      setConversations(data);

    } catch (error) {
      console.error(error);
    }
  };

  // =====================================================
  // LOAD MESSAGES
  // =====================================================

  const loadMessages = async (conversationId: number) => {

    try {

      const response = await fetch(
        `${API_URL}/messages/${conversationId}`
      );

      const data = await response.json();

      setMessages(data);

      setCurrentConversationId(conversationId);

    } catch (error) {
      console.error(error);
    }
  };

  // =====================================================
  // NEW CHAT
  // =====================================================

  const newConversation = () => {

    setCurrentConversationId(null);

    setMessages([
      {
        role: 'assistant',
        content:
          'Olá 👋 Sou sua IA corporativa. Como posso ajudar hoje?'
      }
    ]);
  };

  const sendMessage = async () => {

    if ((!mensagem.trim() && !selectedFile) || loading)
      return;

    const texto = mensagem;

    setMensagem('');

    setMessages((old) => [
      ...old,
      {
        role: 'user',
        content: texto || `📎 ${selectedFile?.name}`
      }
    ]);

    setLoading(true);

    try {

      const formData = new FormData();

      formData.append(
        'mensagem',
        texto
      );

      if (currentConversationId) {
        formData.append(
          'conversation_id',
          String(currentConversationId)
        );
      }

      if (selectedFile) {
        formData.append(
          'file',
          selectedFile
        );
      }

      const response = await fetch(
        `${API_URL}/chat`,
        {
          method: 'POST',
          body: formData
        }
      );

      const data = await response.json();

      if (data.conversation_id) {
        setCurrentConversationId(
          data.conversation_id
        );
      }

      setMessages((old) => [
        ...old,
        {
          role: 'assistant',
          content:
            data.resposta ||
            'Nenhuma resposta encontrada.'
        }
      ]);

      setSelectedFile(null);

      loadConversations();

    } catch (error) {

      setMessages((old) => [
        ...old,
        {
          role: 'assistant',
          content:
            'Erro ao conectar com a IA.'
        }
      ]);

    } finally {

      setLoading(false);

    }
  };

  // =====================================================
  // INIT
  // =====================================================

  useEffect(() => {

    loadConversations();

    newConversation();

  }, []);

  return (
    <div className="min-h-screen bg-black text-white overflow-hidden relative">

      {/* Background */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(59,130,246,0.25),transparent_35%),radial-gradient(circle_at_bottom_right,rgba(168,85,247,0.25),transparent_35%)]" />

      <div className="absolute top-0 left-0 w-[500px] h-[500px] bg-blue-500/20 blur-3xl rounded-full" />
      <div className="absolute bottom-0 right-0 w-[500px] h-[500px] bg-purple-500/20 blur-3xl rounded-full" />

      <div className="relative z-10 flex h-screen">

        {/* SIDEBAR */}
        <aside className="w-80 border-r border-white/10 bg-white/5 backdrop-blur-2xl flex flex-col">

          {/* HEADER */}
          <div className="p-6 border-b border-white/10">

            <div className="flex items-center gap-4">

              <div className="w-14 h-14 rounded-3xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-2xl">
                <Sparkles className="w-7 h-7" />
              </div>

              <div>
                <h1 className="text-2xl font-bold tracking-tight">
                  TUTU AI
                </h1>

                <p className="text-sm text-zinc-400">
                  Inteligência Corporativa
                </p>
              </div>
            </div>
          </div>

          {/* NEW CHAT */}
          <div className="p-4">

            <button
              onClick={newConversation}
              className="w-full flex items-center justify-center gap-3 py-4 rounded-2xl bg-gradient-to-r from-blue-500 to-purple-600 font-semibold hover:scale-[1.02] transition-all duration-300 shadow-2xl"
            >
              <Plus className="w-5 h-5" />
              Nova Conversa
            </button>
          </div>

          {/* CONVERSATIONS */}
          <div className="flex-1 overflow-y-auto px-4 pb-4 space-y-3">

            {conversations.map((conversation) => (

              <button
                key={conversation.id}
                onClick={() =>
                  loadMessages(conversation.id)
                }
                className={`w-full text-left p-4 rounded-2xl transition-all duration-300 border ${currentConversationId === conversation.id
                  ? 'bg-gradient-to-r from-blue-500/20 to-purple-500/20 border-blue-500/30'
                  : 'bg-white/5 hover:bg-white/10 border-white/5 hover:border-white/10'
                  }`}
              >

                <p className="font-medium line-clamp-2">
                  {conversation.titulo}
                </p>

                <p className="text-xs text-zinc-400 mt-2">
                  Conversa #{conversation.id}
                </p>

              </button>
            ))}

          </div>

        </aside>

        {/* MAIN */}
        <main className="flex-1 flex flex-col">

          {/* HEADER */}
          <header className="h-20 border-b border-white/10 bg-white/5 backdrop-blur-2xl px-8 flex items-center justify-between">

            <div>

              <h2 className="text-2xl font-bold tracking-tight">
                Assistente Inteligente
              </h2>

              <p className="text-zinc-400 text-sm mt-1">
                IA integrada com DRG, SQL Server e APIs corporativas
              </p>

            </div>

            <div className="flex items-center gap-3">

              <div className="px-4 py-2 rounded-full bg-emerald-500/20 border border-emerald-500/30 text-emerald-400 text-sm font-medium">
                Online
              </div>

              <div className="w-12 h-12 rounded-full bg-gradient-to-br from-zinc-700 to-zinc-900 border border-white/10 flex items-center justify-center">
                <Bot className="w-5 h-5" />
              </div>

            </div>

          </header>

          {/* CHAT */}
          <div className="flex-1 overflow-y-auto px-8 py-8 space-y-8">

            {messages.map((message, index) => (

              <div
                key={index}
                className={`flex ${message.role === 'user'
                  ? 'justify-end'
                  : 'justify-start'
                  }`}
              >

                <div
                  className={`max-w-4xl rounded-3xl px-6 py-5 shadow-2xl border ${message.role === 'user'
                    ? 'bg-gradient-to-r from-blue-500 to-purple-600 border-blue-500/20'
                    : 'bg-white/5 backdrop-blur-2xl border-white/10'
                    }`}
                >

                  <div className="flex items-center gap-3 mb-4">

                    <div
                      className={`w-10 h-10 rounded-2xl flex items-center justify-center ${message.role === 'user'
                        ? 'bg-white/20'
                        : 'bg-gradient-to-r from-blue-500 to-purple-600'
                        }`}
                    >

                      {message.role === 'user' ? (
                        <User className="w-5 h-5" />
                      ) : (
                        <Bot className="w-5 h-5" />
                      )}

                    </div>

                    <p className="font-semibold">
                      {message.role === 'user'
                        ? 'Você'
                        : 'TUTU AI'}
                    </p>

                  </div>

                  <div className="prose prose-invert max-w-none">

                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        table({ children }) {
                          return (
                            <div className="overflow-x-auto my-4 rounded-2xl border border-white/10">
                              <table className="min-w-full text-sm">
                                {children}
                              </table>
                            </div>
                          );
                        },

                        thead({ children }) {
                          return (
                            <thead className="bg-white/10 teste">
                              {children}
                            </thead>
                          );
                        }, 

                        tr({ children }) {
                          return (
                            <tr className="border-b border-white/10">
                              {children}
                            </tr>
                          );
                        },

                        th({ children }) {
                          return (
                            <th className="px-4 py-3 text-left whitespace-nowrap">
                              {children}
                            </th>
                          );
                        },

                        td({ children }) {
                          return (
                            <td className="px-4 py-3 whitespace-pre-wrap break-words">
                              {children}
                            </td>
                          );
                        },
                        code({
                          inline,
                          className,
                          children,
                          ...props
                        }: any) {

                          const match =
                            /language-(\w+)/.exec(
                              className || ''
                            );

                          const codeString = String(children).replace(
                            /\n$/,
                            ''
                          );

                          return !inline ? (

                            <div className="relative group">

                              {/* HEADER */}
                              <div className="flex items-center justify-between bg-zinc-900 border border-zinc-800 border-b-0 px-4 py-3 rounded-t-2xl">

                                <span className="text-xs text-zinc-400 uppercase tracking-wider">
                                  {match?.[1] || 'code'}
                                </span>

                                <button
                                  onClick={() => {
                                    navigator.clipboard.writeText(
                                      codeString
                                    );
                                  }}
                                  className="text-xs px-3 py-1 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 transition-all duration-300"
                                >
                                  Copiar
                                </button>

                              </div>

                              {/* CODE */}
                              <SyntaxHighlighter
                                style={oneDark}
                                language={
                                  match?.[1] || 'javascript'
                                }
                                PreTag="div"
                                customStyle={{
                                  borderRadius: '0 0 16px 16px',
                                  padding: '20px',
                                  fontSize: '14px',
                                  marginTop: '0',
                                  marginBottom: '20px',
                                  border: '1px solid rgb(39 39 42)'
                                }}
                                {...props}
                              >
                                {codeString}
                              </SyntaxHighlighter>

                            </div>

                          ) : (

                            <code className="bg-zinc-800 px-2 py-1 rounded text-pink-400">
                              {children}
                            </code>

                          );
                        }
                      }}
                    >
                      {message.content}
                    </ReactMarkdown>

                  </div>

                </div>

              </div>
            ))}

            {/* LOADING */}
            {loading && (

              <div className="flex justify-start">

                <div className="bg-white/5 backdrop-blur-2xl border border-white/10 rounded-3xl px-6 py-5">

                  <div className="flex items-center gap-3">

                    <div className="w-3 h-3 bg-white rounded-full animate-bounce" />
                    <div className="w-3 h-3 bg-white rounded-full animate-bounce delay-100" />
                    <div className="w-3 h-3 bg-white rounded-full animate-bounce delay-200" />

                  </div>

                </div>

              </div>
            )}

            <div ref={messagesEndRef} />

          </div>

          {/* INPUT */}
          <div className="p-6 border-t border-white/10 bg-white/5 backdrop-blur-2xl">

            <div className="max-w-6xl mx-auto">

              {selectedFile && (

                <div className=" w-full md:w-[30%] px-4 pt-4 mb-3">

                  <div className="flex items-center justify-between bg-white/5 border border-white/10 rounded-2xl px-4 py-3">

                    <div className="flex items-center gap-3">

                      <div className="text-2xl">
                        📄
                      </div>

                      <div>

                        <p className="text-sm font-medium">
                          {selectedFile.name}
                        </p>

                        <p className="text-xs text-zinc-400">
                          {(selectedFile.size / 1024 / 1024)
                            .toFixed(2)} MB
                        </p>

                      </div>

                    </div>

                    <button
                      onClick={() =>
                        setSelectedFile(null)
                      }
                      className="text-red-400 hover:text-red-300 text-sm"
                    >
                      Remover
                    </button>

                  </div>

                </div>

              )}


              <div className="relative flex items-end rounded-3xl border border-white/10 bg-black/40 backdrop-blur-2xl overflow-hidden shadow-2xl">

                <textarea
                  placeholder="Digite sua pergunta..."
                  value={mensagem}
                  onChange={(e) =>
                    setMensagem(e.target.value)
                  }
                  onKeyDown={(e) => {

                    if (
                      e.key === 'Enter' &&
                      !e.shiftKey
                    ) {
                      e.preventDefault();
                      sendMessage();
                    }
                  }}
                  className="w-full bg-transparent outline-none resize-none px-6 py-5 text-white placeholder:text-zinc-500 min-h-[70px] max-h-[200px]"
                />

                <div className="pr-4 pb-4 flex items-center gap-3">

                  <>
                    <input
                      ref={fileInputRef}
                      type="file"
                      className="hidden"
                      onChange={(e) => {

                        const file = e.target.files?.[0];

                        if (file) {
                          setSelectedFile(file);
                        }
                      }}
                    />

                    <button
                      onClick={() =>
                        fileInputRef.current?.click()
                      }
                      className="w-12 h-12 rounded-2xl bg-white/5 hover:bg-white/10 transition-all duration-300 flex items-center justify-center border border-white/10"
                    >
                      <Paperclip className="w-5 h-5" />
                    </button>
                  </>

                  <button
                    onClick={sendMessage}
                    disabled={loading}
                    className="px-6 h-12 rounded-2xl bg-gradient-to-r from-blue-500 to-purple-600 font-semibold hover:scale-105 transition-all duration-300 shadow-2xl disabled:opacity-50"
                  >
                    {loading
                      ? 'Pensando...'
                      : 'Enviar'}
                  </button>

                </div>

              </div>

              <div className="flex items-center justify-between mt-4 text-xs text-zinc-500 px-2">

                <p>
                  Modelo: TinyLlama • Ollama • FastAPI
                </p>

                <p>
                  TUTU AI © 2026
                </p>

              </div>

            </div>

          </div>

        </main>

      </div>

    </div>
  );
}