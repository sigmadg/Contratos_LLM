// App.tsx - VERSIÓN FINAL, COMPLETA Y CORRECTA

import { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

interface Message {
    text: string;
    sender: 'user' | 'bot';
}

interface FormData {
    prompt: string;
    area: string;
    unidad: string;
    subarea: string;
    proyecto: string;
    folio: string;
}

const preguntas = [
    "¿Podrías darme la descripción de tu desarrollo?",
    "¿De qué área eres?",
    "¿Cuál es tu unidad de negocio?",
    "¿De qué subárea eres?",
    "¿De qué proyecto eres?",
    "¿Cuál es tu folio UUIDv4?",
];

// --- INICIO DEL COMPONENTE APP ---
function App() {
    // --- ESTADOS CENTRALIZADOS Y SIMPLIFICADOS ---
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState('');
    const [paso, setPaso] = useState(0);
    const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
    const [inputJSON, setInputJSON] = useState<Record<string, any> | null>(null);
    const [outputJSONData, setOutputJSONData] = useState<Record<string, any> | null>(null);
    const [formData, setFormData] = useState<FormData | null>(null);
    const [operaciones, setOperaciones] = useState<string[]>([]);
    const [modoAgregandoEndpoint, setModoAgregandoEndpoint] = useState(false);

    // --- EFECTO INICIAL ---
    useEffect(() => {
        setMessages([
            { text: '👋 Hola, vamos a crear tu contrato YAML.', sender: 'bot' },
            { text: preguntas[0], sender: 'bot' }
        ]);
    }, []);

    // --- FUNCIONES AUXILIARES ---
    const getErrorMessage = (error: unknown): string => {
        if (axios.isAxiosError(error)) {
            return error.response?.data?.detail || error.message;
        } else if (error instanceof Error) {
            return error.message;
        }
        return "Error desconocido";
    };

    const isValidUUID = (uuid: string): boolean => {
        const regex = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
        return regex.test(uuid);
    };

    const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>, setFunc: React.Dispatch<React.SetStateAction<any>>) => {
        const file = e.target.files?.[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = () => {
            try {
                const parsed = JSON.parse(reader.result as string);
                setFunc(parsed);
            } catch {
                alert('❌ El archivo no es un JSON válido.');
            }
        };
        reader.readAsText(file);
    };

    // --- LÓGICA PRINCIPAL: FUNCIÓN ÚNICA PARA GENERAR EL YAML ---
    const generarContratoCompleto = async (nuevasOperaciones: string[]) => {
        if (!formData) return;

        const requestData = {
            ...formData,
            input_json: inputJSON || null,
            output_json: outputJSONData || null,
            operaciones: nuevasOperaciones,
        };

        try {
            const response = await axios.post<{ yaml?: string }>(
                "http://localhost:8000/generar-yaml/", // Siempre llamamos a este único endpoint
                requestData
            );

            if (!response.data?.yaml) throw new Error("El servidor no devolvió un YAML válido");

            if (downloadUrl) URL.revokeObjectURL(downloadUrl);
            const newUrl = URL.createObjectURL(new Blob([response.data.yaml], { type: 'text/yaml' }));
            setDownloadUrl(newUrl);
            return true;
        } catch (error) {
            const errorMessage = getErrorMessage(error);
            console.error("Error al generar YAML:", error);
            setMessages(prev => [...prev, { text: `❌ Error al generar el contrato: ${errorMessage}`, sender: 'bot' }]);
            return false;
        }
    };

    // --- MANEJADOR DE EVENTOS PRINCIPAL ---
    const handleSend = async () => {
        if (!input.trim()) return;

        const userMessage: Message = { text: input, sender: 'user' };
        const currentInput = input.trim();
        setInput('');

        // Lógica para agregar un nuevo endpoint
        if (modoAgregandoEndpoint) {
            setMessages(prev => [...prev, userMessage]);
            const nuevasOperaciones = [...operaciones, currentInput];
            const exito = await generarContratoCompleto(nuevasOperaciones);
            if (exito) {
                setOperaciones(nuevasOperaciones);
                setMessages(prev => [...prev, { text: `✅ Endpoint "${currentInput}" agregado. El YAML ha sido actualizado.`, sender: 'bot' }]);
            }
            setModoAgregandoEndpoint(false);
            return;
        }

        // Lógica para el formulario inicial
        if (paso === preguntas.length - 1 && !isValidUUID(currentInput)) {
            setMessages(prev => [...prev, userMessage, {
                text: "❌ Error: El folio debe ser un UUID v4 válido (ejemplo: 550e8400-e29b-41d4-a716-446655440000). Por favor, ingrésalo de nuevo.",
                sender: 'bot'
            }]);
            return;
        }

        setMessages(prev => [...prev, userMessage]);

        if (paso < preguntas.length - 1) {
            setMessages(prev => [...prev, { text: preguntas[paso + 1], sender: 'bot' }]);
            setPaso(paso + 1);
        } else {
            const respuestas = [...messages.filter(m => m.sender === 'user').map(m => m.text), currentInput];
            const newFormData: FormData = {
                prompt: respuestas[0],
                area: respuestas[1],
                unidad: respuestas[2],
                subarea: respuestas[3],
                proyecto: respuestas[4],
                folio: respuestas[5],
            };
            setFormData(newFormData);
            setMessages(prev => [...prev, { text: "✅ Ahora puedes agregar tu endpoint usando el botón ➕.", sender: 'bot' }]);
        }
    };

    // --- RENDERIZADO DEL COMPONENTE ---
    return (
        <div className="app-container">
            <div className="main-content">
                <div className="json-panel left-panel">
                    <h3>JSON de Entrada</h3>
                    <div className="file-upload-container">
                        <label className="file-upload-label">
                            <input type="file" accept=".json" className="file-upload-input" onChange={(e) => handleFileUpload(e, setInputJSON)} />
                            <span className="file-upload-button">Cargar JSON</span>
                        </label>
                    </div>
                    <pre>{inputJSON ? JSON.stringify(inputJSON, null, 2) : "No hay JSON cargado"}</pre>
                </div>

                <div className="chat-container">
                    <div className="chat-header">Asistente YAML COE-API's</div>
                    <div className="chat-box">
                        {messages.map((msg, i) => (
                            <div key={i} className={`message ${msg.sender === 'user' ? 'user-message' : 'bot-message'}`}>
                                <pre style={{ whiteSpace: 'pre-wrap' }}>{msg.text}</pre>
                                {downloadUrl && i === messages.length - 1 && msg.sender === 'bot' && (
                                    <a href={downloadUrl} download="contrato.yaml" style={{ marginTop: '8px', display: 'inline-block', backgroundColor: '#ffd911', padding: '6px 12px', color: '#000', borderRadius: '6px', fontWeight: 'bold', textDecoration: 'none' }}>
                                        📄 Descargar YAML
                                    </a>
                                )}
                            </div>
                        ))}
                    </div>

                    <div className="chat-input">
                        <input
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder={formData ? (modoAgregandoEndpoint ? 'Describe el endpoint (ej: consultar cliente)' : 'Presiona ➕ para agregar un endpoint') : 'Escribe tu respuesta...'}
                            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                            disabled={!!formData && !modoAgregandoEndpoint}
                        />
                        <button onClick={handleSend} disabled={!input.trim() || (!!formData && !modoAgregandoEndpoint)}>Enviar</button>

                        {formData && (
                            <button
                                onClick={() => {
                                    setModoAgregandoEndpoint(true);
                                    setMessages(prev => [...prev, { text: "¿Cuál es la descripción del endpoint que quieres agregar?", sender: 'bot' }]);
                                }}
                                style={{ marginLeft: '8px', backgroundColor: '#c1eaff', padding: '6px 12px', borderRadius: '6px', fontWeight: 'bold' }}
                            >
                                ➕ Agregar Endpoint
                            </button>
                        )}
                    </div>
                </div>

                <div className="json-panel right-panel">
                    <h3>JSON de Salida</h3>
                    <div className="file-upload-container">
                        <label className="file-upload-label">
                            <input type="file" accept=".json" className="file-upload-input" onChange={(e) => handleFileUpload(e, setOutputJSONData)} />
                            <span className="file-upload-button">Cargar JSON</span>
                        </label>
                    </div>
                    <pre>{outputJSONData ? JSON.stringify(outputJSONData, null, 2) : "No hay JSON cargado"}</pre>
                </div>
            </div>
        </div>
    );
}

export default App;