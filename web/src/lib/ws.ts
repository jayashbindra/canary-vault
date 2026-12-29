"use client";

import { useEffect, useRef, useState } from "react";
import { WS_BASE_URL } from "@/lib/api";

export interface WsEnvelope {
  event: string;
  timestamp?: string;
  data?: Record<string, unknown>;
}

export function useCanaryWebSocket(
  path: string | null,
  onEvent: (envelope: WsEnvelope) => void
) {
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);

  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    if (!path) {
      return;
    }
    let active = true;
    let ws: WebSocket | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;

    const connect = () => {
      if (!active) return;
      try {
        ws = new WebSocket(`${WS_BASE_URL}${path}`);
        ws.onopen = () => {
          if (!active) return;
          setConnected(true);
          pingTimer = setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
              ws.send("ping");
            }
          }, 25000);
        };
        ws.onmessage = (msg) => {
          if (!active) return;
          try {
            const parsed = JSON.parse(msg.data) as WsEnvelope;
            if (parsed.event !== "PONG") {
              onEventRef.current(parsed);
            }
          } catch {
            // ignore non-json frames
          }
        };
        ws.onclose = () => {
          if (!active) return;
          setConnected(false);
          if (pingTimer) clearInterval(pingTimer);
          retryTimer = setTimeout(connect, 2500);
        };
        ws.onerror = () => {
          ws?.close();
        };
      } catch {
        setConnected(false);
        retryTimer = setTimeout(connect, 3000);
      }
    };

    connect();
    return () => {
      active = false;
      setConnected(false);
      if (retryTimer) clearTimeout(retryTimer);
      if (pingTimer) clearInterval(pingTimer);
      ws?.close();
    };
  }, [path]);

  return { connected: Boolean(path) && connected };
}
