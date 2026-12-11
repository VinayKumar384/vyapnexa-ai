import {
  LayoutDashboard,
  MessageSquareText,
  Settings,
  ShieldCheck,
  Upload,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  to: string;
  label: string;
  shortLabel: string;
  icon: LucideIcon;
};

export const navItems: NavItem[] = [
  { to: "/", label: "Dashboard", shortLabel: "Home", icon: LayoutDashboard },
  { to: "/upload", label: "Upload data", shortLabel: "Upload", icon: Upload },
  { to: "/data-quality", label: "Data quality", shortLabel: "Quality", icon: ShieldCheck },
  { to: "/assistant", label: "AI assistant", shortLabel: "Ask", icon: MessageSquareText },
  { to: "/settings", label: "Settings", shortLabel: "Settings", icon: Settings },
];
