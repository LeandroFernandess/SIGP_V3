import { Component, type ReactNode } from "react";

import { FailurePage } from "../pages/FailurePage";

/** Propriedades do {@link ErrorBoundary}. */
export interface ErrorBoundaryProps {
  /** Ao mudar (ex.: outra rota), o erro é esquecido. */
  resetKey?: string;
  children: ReactNode;
}

/** Troca a árvore que falhou pela tela de falha geral, sem detalhes técnicos. */
export class ErrorBoundary extends Component<ErrorBoundaryProps, { failed: boolean }> {
  override state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  override componentDidUpdate(previous: ErrorBoundaryProps) {
    if (this.state.failed && previous.resetKey !== this.props.resetKey) {
      this.setState({ failed: false });
    }
  }

  override render() {
    return this.state.failed ? <FailurePage /> : this.props.children;
  }
}
