import { useState } from "react";

export function useVoice(language = "en-IN") {
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [listening, setListening] = useState(false);

  function start(onRecognized) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError("Speech recognition is not supported by this browser.");
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = language;
    recognition.interimResults = false;
    recognition.continuous = false;
    setListening(true);
    setError("");
    recognition.onresult = (event) => {
      const recognized = event.results[0][0].transcript;
      setText(recognized);
      onRecognized?.(recognized);
    };
    recognition.onerror = (event) => setError(event.error || "Voice recognition failed.");
    recognition.onend = () => setListening(false);
    recognition.start();
  }

  return { text, error, listening, start };
}
