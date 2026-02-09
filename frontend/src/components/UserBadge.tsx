import { LogOut, Shield, User as UserIcon } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { ROLE_LABELS } from '../types';

export default function UserBadge() {
  const { user, logout, isAdmin } = useAuth();
  if (!user) return null;

  return (
    <div className="flex items-center gap-3">
      <div className="text-right hidden sm:block">
        <div className="text-sm font-medium text-gray-700 flex items-center gap-1.5">
          {isAdmin && <Shield className="w-3.5 h-3.5 text-amber-500" />}
          {user.full_name}
        </div>
        <div className="text-xs text-gray-500">
          {ROLE_LABELS[user.role]} - {user.company_name}
        </div>
      </div>
      <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
        <UserIcon className="w-4 h-4 text-primary-600" />
      </div>
      <button
        onClick={logout}
        className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
        title="Sign out"
      >
        <LogOut className="w-4 h-4" />
      </button>
    </div>
  );
}
