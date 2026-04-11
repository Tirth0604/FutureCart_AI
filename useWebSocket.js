import { useState, useEffect, useRef, useCallback } from 'react';

const getWsUrl = () => {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws`;
};

export function useWebSocket() {
  const [connected, setConnected] = useState(false);
  const [liveEvents, setLiveEvents] = useState([]);
  const [metrics, setMetrics] = useState({
    active_users: 42, revenue_today: 18420, orders_today: 124, conversion_rate: 4.8,
  });
  const [priceUpdates, setPriceUpdates] = useState([]);
  const wsRef = useRef(null);
  const reconnectTimer = useRef(null);
  const reconnectCount = useRef(0);
  const mountedRef = useRef(true);

  const connect = useCallback(() => {
    if (!mountedRef.current) return;
    try {
      const ws = new WebSocket(getWsUrl());
      wsRef.current = ws;
      ws.onopen = () => { if (mountedRef.current) { setConnected(true); reconnectCount.current = 0; } };
      ws.onmessage = (event) => {
        if (!mountedRef.current) return;
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'init' || msg.type === 'metrics_update') {
            const d = msg.data || {};
            setMetrics(prev => ({
              active_users: d.active_users ?? prev.active_users,
              revenue_today: d.revenue_today ?? prev.revenue_today,
              orders_today: d.orders_today ?? prev.orders_today,
              conversion_rate: d.conversion_rate ?? prev.conversion_rate,
            }));
          }
          if (msg.type === 'live_event') {
            setLiveEvents(prev => [{ ...msg.data, id: Date.now() + Math.random() }, ...prev].slice(0, 25));
          }
          if (msg.type === 'price_update') {
            setPriceUpdates(prev => [msg.data, ...prev].slice(0, 15));
          }
        } catch (e) {}
      };
      ws.onerror = () => { if (mountedRef.current) setConnected(false); };
      ws.onclose = () => {
        if (!mountedRef.current) return;
        setConnected(false);
        reconnectCount.current++;
        const delay = Math.min(2000 * reconnectCount.current, 10000);
        reconnectTimer.current = setTimeout(connect, delay);
      };
    } catch (e) {
      reconnectTimer.current = setTimeout(connect, 4000);
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      clearTimeout(reconnectTimer.current);
      if (wsRef.current) { wsRef.current.onclose = null; wsRef.current.close(); }
    };
  }, [connect]);

  return { connected, liveEvents, metrics, priceUpdates };
}