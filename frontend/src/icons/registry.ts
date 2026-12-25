/**
 * Ícones disponíveis no design system (PRD §12.4). Cada um é importado
 * individualmente, para o build levar só os usados.
 *
 * Ícone que o Lucide não tiver é desenhado nesta pasta (grade de 24 px, traço
 * de 2 px, cantos arredondados) e registrado aqui.
 */
import {
  Bell,
  BookOpen,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CircleCheck,
  ExternalLink,
  Folder,
  Heart,
  House,
  Info,
  Landmark,
  Link2,
  ListChecks,
  Lock,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Plus,
  Settings,
  ShoppingCart,
  Sparkles,
  Stethoscope,
  Sun,
  Trash2,
  TriangleAlert,
  Upload,
  Wallet,
  X,
} from "lucide-react";

import { Google } from "./google";

export const ICONS = {
  "alert-circle": CircleAlert,
  "alert-triangle": TriangleAlert,
  bell: Bell,
  "book-open": BookOpen,
  cart: ShoppingCart,
  check: Check,
  "check-circle": CircleCheck,
  "chevron-down": ChevronDown,
  "chevron-left": ChevronLeft,
  "chevron-right": ChevronRight,
  close: X,
  "external-link": ExternalLink,
  folder: Folder,
  google: Google,
  heart: Heart,
  home: House,
  info: Info,
  landmark: Landmark,
  link: Link2,
  "list-checks": ListChecks,
  lock: Lock,
  logout: LogOut,
  menu: Menu,
  moon: Moon,
  "panel-close": PanelLeftClose,
  "panel-open": PanelLeftOpen,
  pencil: Pencil,
  plus: Plus,
  settings: Settings,
  sparkles: Sparkles,
  stethoscope: Stethoscope,
  sun: Sun,
  trash: Trash2,
  upload: Upload,
  wallet: Wallet,
} as const;

/** Nome de um ícone registrado. */
export type IconName = keyof typeof ICONS;
