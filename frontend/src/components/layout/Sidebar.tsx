'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { clsx } from 'clsx';
import {
  Shield, LayoutDashboard, FileText, AlertTriangle,
  CheckSquare, Download, LogOut, ChevronRight,
} from 'lucide-react';
import Cookies from 'js-cookie';
import toast from 'react-hot-toast';

const NAV_ITEMS = [
  { href: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { href: '/clauses', icon: FileText, label: 'Clauses' },
  { href: '/gaps', icon: AlertTriangle, label: 'Gap Analysis' },
  { href: '/review', icon: CheckSquare, label: 'Review' },
];

export function Sidebar({ contractId }: { contractId?: string }) {
  const pathname = usePathname();
  const router = useRouter();

  const buildHref = (base: string) =>
    contractId ? `${base}?contract=${contractId}` : base;

  const handleLogout = () => {
    Cookies.remove('token');
    toast.success('Logged out.');
    router.push('/auth');
  };

  return (
    <aside className="w-64 bg-[#0f172a] border-r border-surface-border flex flex-col min-h-screen fixed left-0 top-0 z-20">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-surface-border">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-500/10 border border-brand-500/20 flex items-center justify-center">
            <Shield className="w-4 h-4 text-brand-400" />
          </div>
          <div>
            <p className="text-sm font-bold text-slate-100 leading-none">Contract AI</p>
            <p className="text-xs text-slate-500 mt-0.5">Risk Analysis Platform</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map(({ href, icon: Icon, label }) => {
          const fullHref = buildHref(href);
          const isActive = pathname === href;
          return (
            <Link
              key={href}
              href={fullHref}
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all group',
                isActive
                  ? 'bg-brand-500/10 text-brand-400 border border-brand-500/20'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-surface-card'
              )}
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              {label}
              {isActive && <ChevronRight className="w-3 h-3 ml-auto" />}
            </Link>
          );
        })}
      </nav>

      {/* Bottom */}
      <div className="px-3 py-4 border-t border-surface-border space-y-1">
        <button
          onClick={handleLogout}
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-slate-400 hover:text-red-400 hover:bg-red-900/10 w-full transition-all"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
