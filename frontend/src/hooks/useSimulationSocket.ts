import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { SimulationState } from "@/types/api";

export function useSimulationSocket() {
  const [simState, setSimState] = useState<SimulationState | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const retryRef = useRef<number>(1000);
  const unmountedRef = useRef(false);

  const fetchInitial = useCallback(async () => {
    try {
      const state = await api.getSimState();
      if (!unmountedRef.current) {
        setSimState(state);
        setError(null);
      }
    } catch (err: any) {
      if (!unmountedRef.current) {
        setError(err?.message || "Failed to connect to Smart E3mar backend");
      }
    }
  }, []);

  useEffect(() => {
    unmountedRef.current = false;
    fetchInitial();

    let timer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;

    const connect = () => {
      if (unmountedRef.current) return;
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const wsUrl = `${protocol}//${window.location.host}/ws/simulation`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        if (unmountedRef.current) return;
        setConnected(true);
        setError(null);
        retryRef.current = 1000;
        pingTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 15000);
      };

      ws.onmessage = (evt) => {
        if (evt.data === "pong") return;
        try {
          const parsed = JSON.parse(evt.data) as SimulationState;
          if (!unmountedRef.current) {
            setSimState(parsed);
          }
        } catch {
          // ignore non-json frames
        }
      };

      ws.onclose = () => {
        if (pingTimer) clearInterval(pingTimer);
        if (unmountedRef.current) return;
        setConnected(false);
        const delay = Math.min(10000, retryRef.current);
        retryRef.current = delay * 1.5;
        timer = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connect();

    return () => {
      unmountedRef.current = true;
      if (timer) clearTimeout(timer);
      if (pingTimer) clearInterval(pingTimer);
      wsRef.current?.close();
    };
  }, [fetchInitial]);

  return { simState, setSimState, connected, error, refreshState: fetchInitial };
}
