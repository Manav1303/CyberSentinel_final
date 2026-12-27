import { useEffect, useRef, useState } from "react";
import { apiRequest } from "./api";

type Config = { client_id: string | null; setup: boolean; manual: boolean };
type Google = {
  initialize(opts: { client_id: string; callback: (data: { credential: string }) => void }): void;
  renderButton(node: HTMLElement, options: { theme: string; size: string }): void;
};

function identity() {
  return (window as Window & { google?: { accounts: { id: Google } } }).google?.accounts.id;
}

export function GoogleLogin({ onLogin, setManual }: { onLogin: (token: string) => void; setManual: (enabled: boolean) => void }) {
  const [config, setConfig] = useState<Config>();
  const [opening, setOpening] = useState(false);
  const [message, setMessage] = useState("");
  const slot = useRef<HTMLDivElement>(null);
  const login = useRef(onLogin);
  login.current = onLogin;

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Config>("/api/v1/auth/google", { signal: controller.signal })
      .then(value => {
        if (!controller.signal.aborted) {
          setConfig(value);
          setManual(value.manual || !value.client_id);
        }
      }).catch(() => {});
    return () => controller.abort();
  }, [setManual]);

  if (!config?.client_id) return null;
  const client_id = config.client_id;
  const start = () => {
    setOpening(true);
    setMessage("");
    const failed = () => {
      setOpening(false);
      setMessage("Google sign-in unavailable. Try again.");
    };
    const display = () => {
      const gis = identity();
      if (!gis || !slot.current) return failed();
      gis.initialize({ client_id, callback: async ({ credential }) => {
        if (!slot.current || !credential) return;
        if (!config.setup) return login.current(credential);
        try {
          const { subject } = await apiRequest<{subject: string}>("/api/v1/auth/google/subject", {
            method: "POST", headers: { Authorization: "Bearer " + credential },
          });
          setMessage("Verified Google subject for local setup: " + subject + ". Local access remains enabled.");
        } catch {
          setMessage("Google verification failed. Check the configured client and origin.");
        }
      }});
      gis.renderButton(slot.current, { theme: "outline", size: "medium" });
    };
    if (identity()) return display();
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.onload = display;
    script.onerror = failed;
    document.head.appendChild(script);
  };

  return <div className="max-w-xs text-xs">
    {!opening && <button type="button" className="rounded border border-sky-700 px-3 py-2 text-sky-200"
      onClick={start}>{config.setup ? "Verify Google account" : "Google sign-in"}</button>}
    <div ref={slot} />
    {message && <p role="status" className="mt-2 break-words">{message}</p>}
  </div>;
}
