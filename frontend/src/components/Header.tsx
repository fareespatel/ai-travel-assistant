import { useState, useEffect } from 'react';
import { Plane, CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { checkHealth } from '../api/client';
import type { HealthStatus } from '../types';
import UserBadge from './UserBadge';

type StatusState = { type: 'loading' } | { type: 'connected'; data: HealthStatus } | { type: 'error'; message: string };

export function Header() {
  const [status, setStatus] = useState<StatusState>({ type: 'loading' });

  useEffect(() => {
    const checkStatus = async () => {
      try {
        const data = await checkHealth();
        setStatus({ type: 'connected', data });
      } catch (error) {
        setStatus({
          type: 'error',
          message: error instanceof Error ? error.message : 'Backend unavailable',
        });
      }
    };

    checkStatus();
    const interval = setInterval(checkStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  const getStatusIndicator = () => {
    switch (status.type) {
      case 'loading':
        return (
          <div className="flex items-center gap-2 text-gray-500">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-sm hidden sm:inline">Checking...</span>
          </div>
        );
      case 'connected':
        return (
          <div className="flex items-center gap-2 text-green-600" title={`Version: ${status.data.version}`}>
            <CheckCircle className="w-4 h-4" />
            <span className="text-sm font-medium hidden sm:inline">Connected</span>
          </div>
        );
      case 'error':
        return (
          <div className="flex items-center gap-2 text-red-500" title={status.message}>
            <XCircle className="w-4 h-4" />
            <span className="text-sm font-medium hidden sm:inline">Disconnected</span>
          </div>
        );
    }
  };

  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center gap-3">
            <div className="bg-primary-600 p-2 rounded-lg">
              <Plane className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Travel Policy Assistant</h1>
              <p className="text-xs text-gray-500 hidden sm:block">Flight search with automated compliance</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {getStatusIndicator()}
            <div className="w-px h-8 bg-gray-200 hidden sm:block" />
            <UserBadge />
          </div>
        </div>
      </div>
    </header>
  );
}
